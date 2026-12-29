"""Routes must be the same on the whole build and on the split states put back together."""
import json, os, shutil, subprocess, sys, tarfile, time
from pathlib import Path

data, out = map(Path, sys.argv[1:3])
P = {"Portland": (45.5152, -122.6784), "Vancouver WA": (45.6257, -122.6761), "Seattle": (47.6062, -122.3321),
     "Salem": (44.9429, -123.0351), "Bend": (44.0582, -121.3153), "Spokane": (47.6588, -117.4260),
     "Hood River": (45.7054, -121.5215), "White Salmon WA": (45.7276, -121.4865), "Astoria": (46.1879, -123.8313),
     "Long Beach WA": (46.3523, -124.0543), "Longview WA": (46.1382, -122.9382), "Eugene": (44.0521, -123.0868),
     "Kennewick WA": (46.2112, -119.1372), "Pendleton": (45.6721, -118.7886), "Olympia": (47.0379, -122.9007)}
ROUTES = [("Portland", "Vancouver WA"), ("Vancouver WA", "Portland"), ("Hood River", "White Salmon WA"),
          ("Astoria", "Long Beach WA"), ("Salem", "Seattle"), ("Bend", "Spokane"), ("Pendleton", "Kennewick WA"),
          ("Portland", "Longview WA"), ("Portland", "Eugene"), ("Olympia", "Seattle")]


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
    body = json.dumps({"locations": [{"lat": P[x][0], "lon": P[x][1]} for x in (a, b)], "costing": "auto"})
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


states = sorted(p.name.removesuffix("-routing.tar") for p in out.glob("*-routing.tar"))
if states != ["oregon", "washington"]:
    print("The route list only covers Oregon and Washington; skipped.")
    sys.exit()
config("whole", "/data/tiles")
use("joined", states)
use("alone", ["oregon"])
bad = 0
print("| Route | Whole build | Split and rejoined | Same | Oregon only |\n|---|---|---|---|---|")
show = lambda r: f"{r[0]:.1f} km, {r[1] / 60:.1f} min" if isinstance(r, tuple) else r
for a, b in ROUTES:
    whole, joined, alone = (route(n, a, b) for n in ("whole", "joined", "alone"))
    same = isinstance(whole, tuple) and whole == joined
    bad += not same
    print(f"| {a} → {b} | {show(whole)} | {show(joined)} | {'yes' if same else '**NO**'} | {show(alone)} |", flush=True)
print(f"\n{len(ROUTES) - bad} of {len(ROUTES)} identical")
sys.exit(1 if bad else 0)
