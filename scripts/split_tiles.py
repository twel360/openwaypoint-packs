"""Hands a group's Valhalla tiles out by state. A tile that touches two states goes to both."""
import sys, tarfile
from pathlib import Path
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

SIZES = {0: 4.0, 1: 1.0, 2: 0.25}  # degrees per tile at each Valhalla level


def read_poly(path):
    """Geofabrik .poly file: named rings, '!' marks a hole."""
    solid, holes, ring, name = [], [], None, ""
    for line in path.read_text().splitlines()[1:]:
        text = line.strip()
        if text == "END":
            if ring is not None:
                (holes if name.startswith("!") else solid).append(Polygon(ring).buffer(0))
            ring = None
        elif ring is None:
            name, ring = text, []
        elif text:
            ring.append(tuple(map(float, text.split()[:2])))
    shape = unary_union(solid)
    return shape.difference(unary_union(holes)) if holes else shape


def tile_box(rel):
    level, *digits = rel.with_suffix("").parts
    size, number = SIZES[int(level)], int("".join(digits))
    row, col = divmod(number, round(360 / size))
    west, south = -180 + col * size, -90 + row * size
    return box(west, south, west + size, south + size)


def main():
    tiles, osm, out = map(Path, sys.argv[1:4])
    out.mkdir(exist_ok=True)
    files = {p.relative_to(tiles): tile_box(p.relative_to(tiles)) for p in sorted(tiles.rglob("*.gph")) if p.relative_to(tiles).parts[0] in "012"}
    used = {}
    for poly in sorted(osm.glob("*.poly")):
        state, shape = poly.stem, prep(read_poly(poly))
        mine = [rel for rel, area in files.items() if shape.intersects(area)]
        with tarfile.open(out / f"{state}-routing.tar", "w") as tar:
            for rel in mine:
                tar.add(tiles / rel, rel.as_posix())
        for rel in mine:
            used.setdefault(rel, []).append(state)
        print(f"{state}: {len(mine)} tiles, {(out / f'{state}-routing.tar').stat().st_size / 2**20:.0f} MB")
    print(f"{len(files)} tiles built, {sum(len(s) > 1 for s in used.values())} shared, {len(files) - len(used)} outside every state")
    big = [p.name for p in out.glob("*.tar") if p.stat().st_size >= 2**31]
    if big:
        sys.exit(f"Over GitHub's 2 GB file limit: {big}")


if __name__ == "__main__":
    main()
