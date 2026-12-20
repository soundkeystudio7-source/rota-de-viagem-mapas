#!/usr/bin/env bash
set -euo pipefail
cd "$WORK"
# Link da linha "Brazil" em https://download.geofabrik.de/south-america.html
URL=https://download.geofabrik.de/south-america/brazil-latest.osm.pbf
curl -fsSL --retry 5 --retry-delay 30 -o brasil.osm.pbf "$URL"
ESPERADO=$(curl -fsSL --retry 5 "$URL.md5" | awk '{print $1}')
OBTIDO=$(md5sum brasil.osm.pbf | awk '{print $1}')
if [ "$ESPERADO" != "$OBTIDO" ]; then
  echo "::error::MD5 do Geofabrik nao confere (esperado $ESPERADO, obtido $OBTIDO)"; exit 1
fi
echo "MD5 do Geofabrik confere: $OBTIDO"
ls -l brasil.osm.pbf
osmium extract --bbox "$BBOX" --strategy complete_ways brasil.osm.pbf -o trajeto.osm.pbf
osmium fileinfo -g header.option.osmosis_replication_timestamp brasil.osm.pbf > data_dados.txt
# limites de pais e estado inteiros (para a UF das cidades e os "admins" do Valhalla)
osmium tags-filter brasil.osm.pbf r/admin_level=2 r/admin_level=4 -o limites.osm.pbf
rm brasil.osm.pbf
ls -l trajeto.osm.pbf limites.osm.pbf
cat data_dados.txt
df -h /
