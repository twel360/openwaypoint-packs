"""State extracts cut borders at their edges, so Valhalla drops the US and some states. Without the US it
assumes driving on the left and can't look up default speeds. This writes the missing borders as OSM XML.

  admin_supplement.py write <admins.sqlite> <osm folder> <out.osm>   (no file when nothing is missing)
  admin_supplement.py check <admins.sqlite> <osm folder>             (fails when anything is missing)
"""
import json, sqlite3, sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

mode, db, osm = sys.argv[1], sys.argv[2], Path(sys.argv[3])
slugs = {p.stem for p in osm.glob("*.poly")}
states = [s for s in json.loads((Path(__file__).parent.parent / "data/us_states.json").read_text(encoding="utf-8"))["states"]
          if s["name"].lower().replace(" ", "-") in slugs]
if len(states) != len(slugs):
    sys.exit(f"No outline for some of {sorted(slugs)}")
have = {(level, iso): right for level, iso, right in sqlite3.connect(db).execute("select admin_level, iso_code, drive_on_right from admins")}
if mode == "check":
    bad = [key for key in [(2, "US")] + [(4, s["code"]) for s in states] if have.get(key) != 1]
    print("admins:", have)
    sys.exit(f"Missing or wrong driving side: {bad}" if bad else 0)

areas = [] if (2, "US") in have else [("2", "US", "United States", [[(-180, 15), (-60, 15), (-60, 72), (-180, 72)]])]
for s in states:
    if (4, s["code"]) not in have:
        rings = [list(zip(r[::2], r[1::2])) for r in s["rings"]]
        areas.append(("4", s["code"], s["name"], [r[:-1] if r[0] == r[-1] else r for r in rings]))
if not areas:
    sys.exit()
nodes, ways, rels = [], [], []
node, way = 90_000_000_000, 91_000_000_000
for i, (level, iso, name, rings) in enumerate(areas):
    members = []
    for ring in rings:
        first = node
        for lon, lat in ring:
            nodes.append(f'<node id="{node}" version="1" lat="{lat}" lon="{lon}"/>')
            node += 1
        refs = "".join(f'<nd ref="{n}"/>' for n in [*range(first, node), first])
        ways.append(f'<way id="{way}" version="1">{refs}</way>')
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        members.append(f'<member type="way" ref="{way}" role="{"outer" if area >= 0 else "inner"}"/>')
        way += 1
    tags = {"type": "boundary", "boundary": "administrative", "admin_level": level, "name": name, "name:en": name,
            "driving_side": "right", "ISO3166-1" if level == "2" else "ISO3166-2": iso if level == "2" else f"US-{iso}"}
    rels.append(f'<relation id="{92_000_000_000 + i}" version="1">{"".join(members)}'
                + "".join(f"<tag k={quoteattr(k)} v={quoteattr(v)}/>" for k, v in tags.items()) + "</relation>")
Path(sys.argv[4]).write_text('<osm version="0.6">\n' + "\n".join(nodes + ways + rels) + "\n</osm>\n", encoding="utf-8")
print("Added borders:", [a[2] for a in areas])
