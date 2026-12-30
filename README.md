# OpenWaypoint offline packs

Offline maps and road data for the OpenWaypoint Android app, so it can draw the map and plan routes with no signal.
The app downloads these for you: open **Offline maps** and tick the states you want.

- [`states`](https://github.com/twel360/openwaypoint-packs/releases/tag/states) holds `index.json`, the list the app reads.
- `us-<date>` releases hold two files per state: `<state>-map.pmtiles` (the map) and `<state>-routing.tar` (the roads).
  States from the same build fit together, so routes can cross their borders.
- The [latest release](https://github.com/twel360/openwaypoint-packs/releases/latest) is the older
  Oregon, Washington and Idaho pack used by app versions before 2.2.

"Build whole US" makes a new set every three months.

Contains data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under
the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Map tiles © [OpenMapTiles](https://openmaptiles.org/).
Built with [Valhalla](https://github.com/valhalla/valhalla), [Planetiler](https://github.com/onthegomap/planetiler) and Geofabrik extracts.
