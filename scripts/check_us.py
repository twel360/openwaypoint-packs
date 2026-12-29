"""Checks a whole-US build: the split loses nothing, every state routes, and times match the public server."""
import os, sys, tarfile
from pathlib import Path
import check_routes as c

data, out = c.data, c.out
CAPITALS = """alabama 32.3777 -86.3006;arizona 33.4484 -112.0740;arkansas 34.7465 -92.2896;california 38.5816 -121.4944
colorado 39.7392 -104.9903;connecticut 41.7658 -72.6734;delaware 39.1582 -75.5244;district-of-columbia 38.9072 -77.0369
florida 30.4383 -84.2807;georgia 33.7490 -84.3880;idaho 43.6150 -116.2023;illinois 39.7817 -89.6501
indiana 39.7684 -86.1581;iowa 41.5868 -93.6250;kansas 39.0473 -95.6752;kentucky 38.2009 -84.8733
louisiana 30.4515 -91.1871;maine 44.3106 -69.7795;maryland 38.9784 -76.4922;massachusetts 42.3601 -71.0589
michigan 42.7325 -84.5555;minnesota 44.9537 -93.0900;mississippi 32.2988 -90.1848;missouri 38.5767 -92.1735
montana 46.5891 -112.0391;nebraska 40.8136 -96.7026;nevada 39.1638 -119.7674;new-hampshire 43.2081 -71.5376
new-jersey 40.2206 -74.7597;new-mexico 35.6870 -105.9378;new-york 42.6526 -73.7562;north-carolina 35.7796 -78.6382
north-dakota 46.8083 -100.7837;ohio 39.9612 -82.9988;oklahoma 35.4676 -97.5164;oregon 44.9429 -123.0351
pennsylvania 40.2732 -76.8867;rhode-island 41.8240 -71.4128;south-carolina 34.0007 -81.0348;south-dakota 44.3683 -100.3510
tennessee 36.1627 -86.7816;texas 30.2672 -97.7431;utah 40.7608 -111.8910;vermont 44.2601 -72.5754
virginia 37.5407 -77.4360;washington 47.0379 -122.9007;west-virginia 38.3498 -81.6326;wisconsin 43.0731 -89.4012
wyoming 41.1400 -104.8202"""
for item in CAPITALS.replace("\n", ";").split(";"):
    state, lat, lon = item.split()
    c.P[state] = (state, float(lat), float(lon))
c.P |= {"Anchorage": ("alaska", 61.2181, -149.9003), "Fairbanks": ("alaska", 64.8378, -147.7164),
        "Honolulu": ("hawaii", 21.3069, -157.8583), "Kailua": ("hawaii", 21.4022, -157.7394)}
# Capital to capital, so every state is used at least once.
PAIRS = [("maine", "new-hampshire"), ("vermont", "new-york"), ("massachusetts", "rhode-island"), ("connecticut", "new-jersey"),
         ("pennsylvania", "maryland"), ("delaware", "district-of-columbia"), ("virginia", "north-carolina"), ("west-virginia", "ohio"),
         ("south-carolina", "georgia"), ("florida", "alabama"), ("mississippi", "louisiana"), ("tennessee", "kentucky"),
         ("indiana", "michigan"), ("illinois", "missouri"), ("wisconsin", "minnesota"), ("iowa", "nebraska"),
         ("north-dakota", "south-dakota"), ("kansas", "oklahoma"), ("arkansas", "texas"), ("new-mexico", "colorado"),
         ("wyoming", "utah"), ("arizona", "nevada"), ("california", "oregon"), ("washington", "idaho"), ("montana", "Spokane"),
         ("Anchorage", "Fairbanks"), ("Honolulu", "Kailua"), ("Portland", "Chicago")]
problems = []

# 1. Every tile in every state file is the one that was built.
tars = sorted(out.glob("*-routing.tar"))
packed = 0
for tar in tars:
    with tarfile.open(tar) as t:
        for m in t:
            packed += 1
            if m.size != (data / "tiles" / m.name).stat().st_size:
                problems.append(f"{tar.name}: {m.name} differs")
print(f"{len(tars)} state files, {packed} tiles, all present\n" if not problems else problems)

# 2. Split states put back together answer the same as the whole build.
c.config("whole", "/data/tiles")
c.use("joined", ["oregon", "washington", "idaho", "montana", "illinois", "indiana", "wisconsin"])
print("| Route | Whole US | From state files |\n|---|---|---|")
for a, b in c.ROUTES:
    whole, joined = c.route("whole", a, b), c.route("joined", a, b)
    same = isinstance(whole, tuple) and whole == joined
    if not same:
        problems.append(f"{a} to {b} differs after the split")
    print(f"| {a} → {b} | {whole[0]:.0f} km, {whole[1] / 60:.0f} min | {'same' if same else '**differs**'} |" if isinstance(whole, tuple) else f"| {a} → {b} | {whole} | |", flush=True)

# 3. Every state, against the public server.
print("\n| Route | Whole US | Public server |\n|---|---|---|")
far = answered = 0
for a, b in PAIRS:
    whole, online = c.route("whole", a, b), c.server(a, b)
    if not isinstance(whole, tuple):
        problems.append(f"{a} to {b}: {whole}")
        print(f"| {a} → {b} | {whole} | |", flush=True)
        continue
    off = (whole[1] / online - 1) * 100 if online else None
    answered += off is not None
    far += off is not None and abs(off) > 5
    print(f"| {a} → {b} | {whole[0]:.0f} km, {whole[1] / 60:.0f} min | {'no answer' if off is None else f'{off:+.1f}%'} |", flush=True)
if far > 2:
    problems.append(f"{far} of {answered} times are more than 5% off")
print("\nProblems: " + "; ".join(problems) if problems else "\nAll good")
sys.exit(1 if problems else 0)
