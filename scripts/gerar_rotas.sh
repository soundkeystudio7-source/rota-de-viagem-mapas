#!/usr/bin/env bash
# Tiles do Valhalla + valhalla_tiles.tar (formato do valhalla-mobile).
set -euo pipefail
V="$HOME/valhalla-instalado"
export PATH="$V/bin:$PATH" LD_LIBRARY_PATH="$V/lib:${LD_LIBRARY_PATH:-}"
cd "$WORK"
valhalla_build_config \
  --mjolnir-tile-dir "$WORK/tiles" \
  --mjolnir-tile-extract "$OUT/valhalla_tiles.tar" \
  --mjolnir-admin "$WORK/admins.sqlite" \
  --mjolnir-timezone "$WORK/timezones.sqlite" > valhalla.json
valhalla_build_timezones > timezones.sqlite || { echo "::warning::sem fusos horarios"; rm -f timezones.sqlite; }
valhalla_build_admins -c valhalla.json limites.osm.pbf
rm limites.osm.pbf
valhalla_build_tiles -c valhalla.json trajeto.osm.pbf > tiles.log 2>&1 || { tail -60 tiles.log; exit 1; }
tail -5 tiles.log
valhalla_build_extract -c valhalla.json -v
rm -rf "$WORK/tiles" admins.sqlite timezones.sqlite
ls -l "$OUT/valhalla_tiles.tar"
df -h /
