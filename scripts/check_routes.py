"""Routes must be the same on the whole build and on the split states put back together."""
import json, os, shutil, subprocess, sys, tarfile, time, urllib.request
from pathlib import Path

data, out = map(Path, sys.argv[1:3])
# place: (state, lat, lon)
P = {"Portland": ("oregon", 45.5152, -122.6784), "Vancouver WA": ("washington", 45.6257, -122.6761),
     "Seattle": ("washington", 47.6062, -122.3321), "Salem": ("oregon", 44.9429, -123.0351),
     "Bend": ("oregon", 44.0582, -121.3153), "Spokane": ("washington", 47.6588, -117.4260),
     "Hood River": ("oregon", 45.7054, -121.5215), "White Salmon": ("washington", 45.7276, -121.4865),
     "Astoria": ("oregon", 46.1879, -123.8313), "Long Beach WA": ("washington", 46.3523, -124.0543),
     "Boise": ("idaho", 43.6150, -116.2023), "Coeur d'Alene": ("idaho", 47.6777, -116.7805),
     "Missoula": ("montana", 46.8721, -113.9940), "Billings": ("montana", 45.7833, -108.5007),
     "Chicago": ("illinois", 41.8781, -87.6298), "Springfield IL": ("illinois", 39.7817, -89.6501),
     "Indianapolis": ("indiana", 39.7684, -86.1581), "Gary": ("indiana", 41.5934, -87.3464),
     "Milwaukee": ("wisconsin", 43.0389, -87.9065), "Madison": ("wisconsin", 43.0731, -89.4012),
     "Evansville": ("indiana", 37.9716, -87.5711), "Rockford": ("illinois", 42.2711, -89.0940)}
ROUTES = [("Portland", "Vancouver WA"), ("Vancouver WA", "Portland"), ("Hood River", "White Salmon"),
          ("Astoria", "Long Beach WA"), ("Salem", "Seattle"), ("Bend", "Spokane"), ("Portland", "Boise"),
          ("Spokane", "Coeur d'Alene"), ("Coeur d'Alene", "Missoula"), ("Seattle", "Billings"),
          ("Chicago", "Gary"), ("Chicago", "Milwaukee"), ("Rockford", "Madison"), ("Chicago", "Indianapolis"),
          ("Springfield IL", "Evansville"), ("Milwaukee", "Indianapolis"), ("Springfield IL", "Chicago"), ("Madison", "Milwaukee")]


def use(name, states):
    folder = data / name
    shutil.rmtree(folder, ignore_errors=True)
    for state in states:
        with tarfile.open(out / f"{state}-routing.tar") as tar:
            tar.extractall(folder, filter="data")
    config(name, f"/data/{name}")


def config(name, tile_dir):
    c = json.loads((data / "valhalla.json").read_text())
    c["mjolnir"].update(tile_dir=tile_dir, tile_extract="", traffic_extract="", admin="", timezone="")
    (data / f"{name}.json").write_text(json.dumps(c))


def route(name, a, b):
    body = json.dumps({"locations": [{"lat": P[x][1], "lon": P[x][2]} for x in (a, b)], "costing": "auto"})
    started = time.time()
    run = subprocess.run(["docker", "run", "--rm", "-v", f"{data.resolve()}:/data", "--entrypoint", "valhalla_service",
                          os.environ["VALHALLA"], f"/data/{name}.json", "route", body], capture_output=True, text=True, timeout=300)
    for line in run.stdout.splitlines():
        if line.startswith("{"):
            answer = json.loads(line)
            if "trip" in answer:
                trip = answer["trip"]
                return trip["summary"]["length"], trip["summary"]["time"], "".join(l["shape"] for l in trip["legs"])
            return f"refused: {answer.get('error')}"
    return f"no answer (exit {run.returncode}, {time.time() - started:.0f} s): {(run.stderr or run.stdout)[-200:]}"


def server(a, b):
    """The same trip on the public server, to catch wrong speeds. A busy server doesn't fail the build."""
    time.sleep(2)
    body = json.dumps({"locations": [{"lat": P[x][1], "lon": P[x][2]} for x in (a, b)], "costing": "auto"}).encode()
    ask = urllib.request.Request("https://valhalla1.openstreetmap.de/route", body,
                                 {"Content-Type": "application/json", "User-Agent": "openwaypoint-packs-check/1.0"})
    try:
        with urllib.request.urlopen(ask, timeout=30) as answer:
            return json.load(answer)["trip"]["summary"]["time"]
    except Exception as error:
        print(f"server: {error}", file=sys.stderr)


def main():
    states = sorted(p.name.removesuffix("-routing.tar") for p in out.glob("*-routing.tar"))
    routes = [(a, b) for a, b in ROUTES if P[a][0] in states and P[b][0] in states]
    untested = set(states) - {P[x][0] for pair in routes for x in pair}
    if untested:
        sys.exit(f"Add test routes for {sorted(untested)}")
    config("whole", "/data/tiles")
    use("joined", states)
    bad = 0
    print("| Route | Whole build | Split and rejoined | Same | Public server |\n|---|---|---|---|---|")
    show = lambda r: f"{r[0]:.1f} km, {r[1] / 60:.1f} min" if isinstance(r, tuple) else r
    for a, b in routes:
        whole, joined, online = route("whole", a, b), route("joined", a, b), server(a, b)
        same = isinstance(whole, tuple) and whole == joined
        off = (whole[1] / online - 1) * 100 if same and online else None
        bad += not same or (off is not None and abs(off) > 5)
        print(f"| {a} → {b} | {show(whole)} | {show(joined)} | {'yes' if same else '**NO**'} | {'no answer' if off is None else f'{off:+.1f}%'} |", flush=True)
    print(f"\n{bad} of {len(routes)} routes failed")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
