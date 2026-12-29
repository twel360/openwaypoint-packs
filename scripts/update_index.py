"""Replaces the built states in index.json: update_index.py <index> <files> <build id> <data date> <base url>"""
import hashlib, json, sys, tarfile
from pathlib import Path

index, files, build, date, base = Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:6]
names = {s["name"].lower().replace(" ", "-"): s for s in json.loads((Path(__file__).parent.parent / "data/us_states.json").read_text(encoding="utf-8"))["states"]}


def entry(path):
    with path.open("rb") as f:
        return {"url": f"{base}/{path.name}", "sizeBytes": path.stat().st_size, "sha256": hashlib.file_digest(f, "sha256").hexdigest()}


data = json.loads(index.read_text())
states = {s["code"]: s for s in data["states"]}
for tar in sorted(files.glob("*-routing.tar")):
    slug = tar.name.removesuffix("-routing.tar")
    with tarfile.open(tar) as t:
        unpacked = sum(m.size for m in t)
    states[names[slug]["code"]] = {
        "code": names[slug]["code"], "name": names[slug]["name"], "buildId": build, "dataDate": date, "engineVersion": "3.9.3",
        "map": entry(files / f"{slug}-map.pmtiles"), "routing": entry(tar) | {"unpackedBytes": unpacked}}
data["states"] = sorted(states.values(), key=lambda s: s["name"])
index.write_text(json.dumps(data, separators=(",", ":")))
print(json.dumps(data, indent=1))
