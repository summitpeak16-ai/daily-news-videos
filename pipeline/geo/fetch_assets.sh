#!/bin/sh
# Downloads the free map assets (NASA Blue Marble via three-globe, Natural Earth countries) and builds the globe texture.
set -e
D=$(dirname "$0"); mkdir -p "$D/assets"
curl -sSL -o "$D/assets/earth-blue-marble.jpg" https://raw.githubusercontent.com/vasturiano/three-globe/master/example/img/earth-blue-marble.jpg
curl -sSL -o "$D/assets/ne_50m_admin_0_countries.geojson" https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson
python3 "$D/prep_map.py"
