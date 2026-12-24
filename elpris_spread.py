from datetime import date, datetime, timedelta
import json
import urllib.error
import urllib.request

AREA = "SE3"  # Ändra till SE1, SE2, SE3 eller SE4 vid behov
INCLUDE_MOMS = False  # Sätt till True för att lägga på 25 % moms

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json,text/plain,*/*",
    "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8",
}

def calc_stats(slots, factor):
  if not slots:
    return None
  low_slot = min(slots, key=lambda s: s["SEK_per_kWh"])
  high_slot = max(slots, key=lambda s: s["SEK_per_kWh"])
  low_p = low_slot["SEK_per_kWh"] * factor
  high_p = high_slot["SEK_per_kWh"] * factor
  low_t = datetime.fromisoformat(low_slot["time_start"]).strftime("%H:%M")
  high_t = datetime.fromisoformat(high_slot["time_start"]).strftime("%H:%M")
  return low_p, low_t, high_p, high_t, high_p - low_p

def fmt_kr(value):
  return f"{value:>6.3f} kr"

today = date.today()
start = today.replace(day=1)
end = today + timedelta(days=1)
total_days = (end - start).days + 1
factor = 1.25 if INCLUDE_MOMS else 1.0

unit = "kr/kWh inkl. moms" if INCLUDE_MOMS else "kr/kWh exkl. moms"
print(f"15-minuterspriser {AREA} ({start:%Y-%m}) – {unit}")
print(
    f"{'Datum':<11} {'Lägst (tid)':<19} {'Högst (tid)':<19} "
    f"{'00-11:59':>10} {'12-23:59':>10} {'Total':>10}"
)
print("-" * 84)

host = "www." + "elprisetjustnu" + ".se"
for offset in range(total_days):
  current = start + timedelta(days=offset)
  path = "/".join([
      "api",
      "v1",
      "prices",
      str(current.year),
      f"{current:%m}-{current:%d}_{AREA}.json",
  ])
  url = "https://" + host + "/" + path
  try:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
      slots = json.loads(resp.read().decode("utf-8"))

    fm_slots = [
        s for s in slots if datetime.fromisoformat(s["time_start"]).hour < 12
    ]
    em_slots = [
        s for s in slots if datetime.fromisoformat(s["time_start"]).hour >= 12
    ]

    fm_stats = calc_stats(fm_slots, factor)
    em_stats = calc_stats(em_slots, factor)
    tot_stats = calc_stats(slots, factor)

    if tot_stats is None:
      print(f"{current:%Y-%m-%d}  Ingen data")
    else:
      low_p, low_t, high_p, high_t, tot_spread = tot_stats
      fm_str = fmt_kr(fm_stats[4]) if fm_stats else "    saknas"
      em_str = fmt_kr(em_stats[4]) if em_stats else "    saknas"
      tot_str = fmt_kr(tot_spread)
      print(
          f"{current:%Y-%m-%d}  "
          f"{low_p:>6.3f} kr ({low_t})  "
          f"{high_p:>6.3f} kr ({high_t})  "
          f"{fm_str:>10} {em_str:>10} {tot_str:>10}"
      )
  except urllib.error.HTTPError as exc:
    if not (current > today and exc.code == 404):
      print(f"{current:%Y-%m-%d}  Kunde inte hämta data ({exc})")
  except Exception as exc:
    print(f"{current:%Y-%m-%d}  Kunde inte hämta data ({exc})")
