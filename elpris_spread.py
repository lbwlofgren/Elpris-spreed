from datetime import date, datetime, timedelta
import json
import urllib.request
import urllib.error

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

today = date.today()
end = today + timedelta(days=1)
start = today.replace(day=1)
factor = 1.25 if INCLUDE_MOMS else 1.0

unit = "kr/kWh inkl. moms" if INCLUDE_MOMS else "kr/kWh exkl. moms"
print(f"15-minuterspriser {AREA} ({start:%Y-%m}) – {unit}")
print(f"{'Datum':<12} {'Lägst (tid)':<22} {'Högst (tid)':<22} {'Spread':>10}")
print("-" * 69)

current = start
while current <= end:
  url = (
      f"https://www.elprisetjustnu.se/api/v1/prices/"
      f"{current.year}/{current:%m}-{current:%d}_{AREA}.json"
  )
  try:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=15) as resp:
      slots = json.loads(resp.read().decode("utf-8"))

    low = min(slots, key=lambda s: s["SEK_per_kWh"])
    high = max(slots, key=lambda s: s["SEK_per_kWh"])

    low_price = low["SEK_per_kWh"] * factor
    high_price = high["SEK_per_kWh"] * factor
    spread = high_price - low_price

    low_time = datetime.fromisoformat(low["time_start"]).strftime("%H:%M")
    high_time = datetime.fromisoformat(high["time_start"]).strftime("%H:%M")

    print(
        f"{current:%Y-%m-%d}   "
        f"{low_price:>6.3f} kr ({low_time})    "
        f"{high_price:>6.3f} kr ({high_time})    "
        f"{spread:>6.3f} kr"
    )
  except urllib.error.HTTPError as exc:
    if not (current > today and exc.code == 404):
      print(f"{current:%Y-%m-%d}   Kunde inte hämta data ({exc})")
  except Exception as exc:
    print(f"{current:%Y-%m-%d}   Kunde inte hämta data ({exc})")

  current += timedelta(days=1)
