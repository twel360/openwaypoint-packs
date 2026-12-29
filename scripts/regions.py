"""Turns Geofabrik .poly files into GeoJSON for `pmtiles extract`: regions.py <osm folder> <out folder>"""
import json, sys
from pathlib import Path
from shapely.geometry import mapping
from split_tiles import read_poly

for poly in Path(sys.argv[1]).glob("*.poly"):
    Path(sys.argv[2], f"{poly.stem}.geojson").write_text(json.dumps(mapping(read_poly(poly))))
