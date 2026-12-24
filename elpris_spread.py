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


def calc_spread(slots, factor):
  if not slots:
    return None
  low = min(s["SEK_per_kWh"] for s in slots) * factor
  high = max(s["SEK_per_kWh"] for s in slots) * factor
  return high - low


def fmt_kr(value):
  return f"{value:>6.3f} kr" if value is not None else "    saknas"


today = date.today()
start = today.replace(day=1)
end = today + timedelta(days=1)
factor = 1.25 if INCLUDE_MOMS else 1.0

unit = "kr/kWh inkl. moms" if INCLUDE_MOMS else "kr/kWh exkl. moms"
print(f"15-minutersspread {AREA} ({start:%Y-%m}) – {unit}")
print(f"{'Datum':<12} {'00:00-11:59':>12} {'12:00-23:59':>12} {'Total':>12}")
print("-" * 51)

current = start
while current <= end:
  current = start
while current <= end:
  host = "www." + "elprisetjustnu" + ".se"
  path = "/".join([
      "api",
      "v1",
      "prices",
      str(current.year),
      f"{current:%m}-{current:%d}_{AREA}.json",
  ])
  url = "https://" + host + "/" + path
  try:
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

    fm_spread = calc_spread(fm_slots, factor)
    em_spread = calc_spread(em_slots, factor)
    tot_spread = calc_spread(slots, factor)

    print(
        f"{current:%Y-%m-%d}   "
        f"{fmt_kr(fm_spread):>12} "
        f"{fmt_kr(em_spread):>12} "
        f"{fmt_kr(tot_spread):>12}"
    )
  except urllib.error.HTTPError as exc:
    if not (current > today and exc.code == 404):
      print(f"{current:%Y-%m-%d}   Kunde inte hämta data ({exc})")
  except Exception as exc:
    print(f"{current:%Y-%m-%d}   Kunde inte hämta data ({exc})")

  current += timedelta(days=1)
