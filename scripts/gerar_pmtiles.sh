#!/usr/bin/env bash
# Basemap da Protomaps (Planetiler) recortado no retangulo do trajeto.
set -euo pipefail
cd "$WORK"
git init -q basemaps
cd basemaps
git fetch -q --depth 1 https://github.com/protomaps/basemaps.git "$BASEMAPS_COMMIT"
git checkout -q FETCH_HEAD
cd tiles
mvn -B -q clean package -DskipTests
mkdir -p data/sources
mv "$WORK/trajeto.osm.pbf" data/sources/trajeto.osm.pbf
IFS=, read -r O S L N <<< "$BBOX"
# O Planetiler so le o recorte dentro de uma FeatureCollection.
echo "{\"type\":\"FeatureCollection\",\"features\":[{\"type\":\"Feature\",\"properties\":{},\"geometry\":{\"type\":\"Polygon\",\"coordinates\":[[[$O,$S],[$L,$S],[$L,$N],[$O,$N],[$O,$S]]]}}]}" > trajeto.geojson
java -Xmx8g -jar target/*-with-deps.jar --area=trajeto --clip=trajeto.geojson --download --force \
  --output="$OUT/trajeto.pmtiles" > "$WORK/planetiler.log" 2>&1 || { tail -60 "$WORK/planetiler.log"; exit 1; }
tail -25 "$WORK/planetiler.log"
df -h /
cd "$WORK"
rm -rf basemaps
ls -l "$OUT/trajeto.pmtiles"
