"""radares.json, postos.json e lugares.sqlite a partir do trajeto.osm.pbf."""
import os, sqlite3
from shapely.geometry import Point, shape
from shapely.prepared import prep
from comum import *

PBF = caminho("trajeto.osm.pbf")
UFS = {"BR-PA": "PA", "BR-MA": "MA", "BR-TO": "TO", "BR-PI": "PI"}

# UF por poligono dos estados
estados = []
for f in exportar(caminho("limites.osm.pbf"), ["r/admin_level=4"], "estados", "polygon"):
    uf = UFS.get(f["properties"].get("ISO3166-2"))
    if uf and f["properties"].get("admin_level") == "4":
        estados.append((uf, prep(shape(f["geometry"]))))
print("Estados com poligono:", sorted({u for u, _ in estados}))


def uf_de(lat, lon):
    p = Point(lon, lat)
    return next((u for u, g in estados if g.contains(p)), "")


# radares
radares = []
for f in exportar(PBF, ["n/highway=speed_camera"], "radares", "point"):
    t = f["properties"]
    if t.get("highway") != "speed_camera":
        continue
    lat, lon = centro(f["geometry"])
    r = {"lat": round(lat, 6), "lon": round(lon, 6)}
    if t.get("maxspeed"):
        r["maxspeed"] = t["maxspeed"]
    radares.append(r)
gravar_json(saida("radares.json"), radares)
print("Radares:", len(radares))

# postos
postos, vistos = [], set()
for f in exportar(PBF, ["nwr/amenity=fuel"], "postos"):
    t = f["properties"]
    if t.get("amenity") != "fuel":
        continue
    lat, lon = centro(f["geometry"])
    chave = (round(lat, 4), round(lon, 4), t.get("name"))
    if chave in vistos:
        continue
    vistos.add(chave)
    postos.append({"lat": round(lat, 6), "lon": round(lon, 6), "nome": t.get("name", ""), "brand": t.get("brand", "")})
gravar_json(saida("postos.json"), postos)
print("Postos:", len(postos))

# cidades
cidades, bairros = [], []
for f in exportar(PBF, ["n/place"], "places", "point"):
    t = f["properties"]
    lugar, nome = t.get("place"), t.get("name")
    if not nome:
        continue
    lat, lon = centro(f["geometry"])
    item = (nome, lat, lon, uf_de(lat, lon))
    if lugar in ("city", "town", "village"):
        cidades.append(item + (lugar,))
    elif lugar in ("suburb", "neighbourhood", "quarter", "hamlet"):
        bairros.append(item)
print("Cidades/vilas:", len(cidades), "Bairros/povoados:", len(bairros))
gravar_json(caminho("cidades.json"),
            [{"nome": n, "lat": a, "lon": o, "uf": u, "place": p} for n, a, o, u, p in cidades])

# indice simples em grade para achar a cidade mais proxima
grade = {}
for c in cidades:
    grade.setdefault((int(c[1] * 4), int(c[2] * 4)), []).append(c)


def cidade_perto(lat, lon):
    i, j = int(lat * 4), int(lon * 4)
    for raio in (1, 2, 4, 8, 16):
        cand = [c for a in range(i - raio, i + raio + 1) for b in range(j - raio, j + raio + 1)
                for c in grade.get((a, b), ())]
        if cand:
            # cidades "puxam" mais longe que vilas
            peso = {"city": 0.35, "town": 0.6, "village": 1.0}
            c = min(cand, key=lambda c: km((lat, lon), (c[1], c[2])) * peso[c[4]])
            return c[0], c[3]
    return "", uf_de(lat, lon)


db = saida("lugares.sqlite")
if os.path.exists(db):
    os.remove(db)
con = sqlite3.connect(db)
con.execute("CREATE TABLE lugares(id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, nome TEXT NOT NULL, "
            "categoria TEXT NOT NULL, cidade TEXT NOT NULL, uf TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL)")
SQL = "INSERT INTO lugares(tipo,nome,categoria,cidade,uf,lat,lon) VALUES(?,?,?,?,?,?,?)"
for n, a, o, u, p in cidades:
    con.execute(SQL, ("cidade", n, p, n, u, a, o))
for n, a, o, u in bairros:
    c, uc = cidade_perto(a, o)
    con.execute(SQL, ("bairro", n, "", c, u or uc, a, o))

ruas = {}
for f in exportar(PBF, ["w/highway"], "ruas", "linestring"):
    t = f["properties"]
    if not t.get("highway") or not t.get("name"):
        continue
    lat, lon = centro(f["geometry"])
    c, u = cidade_perto(lat, lon)
    ruas.setdefault((t["name"], c, u), (lat, lon))
for (n, c, u), (a, o) in ruas.items():
    con.execute(SQL, ("rua", n, "", c, u, a, o))
print("Ruas com nome:", len(ruas))

CHAVES = ("amenity", "shop", "tourism", "leisure", "office", "historic", "healthcare", "aeroway", "man_made", "building")
pois = set()
for f in exportar(PBF, ["nwr/" + k for k in CHAVES], "pois"):
    t = f["properties"]
    k = next((k for k in CHAVES if t.get(k)), None)
    if not k or not t.get("name") or t.get("highway") or t.get("place"):
        continue
    lat, lon = centro(f["geometry"])
    chave = (t["name"], round(lat, 3), round(lon, 3))
    if chave in pois:
        continue
    pois.add(chave)
    c, u = cidade_perto(lat, lon)
    con.execute(SQL, ("ponto", t["name"], k + "=" + t[k], c, u, lat, lon))
print("Pontos de interesse:", len(pois))

# FTS4: funciona em todo Android do minSdk 26, e ignora acentos
con.execute('CREATE VIRTUAL TABLE lugares_fts USING fts4(content="lugares", nome, cidade, '
            'tokenize=unicode61 "remove_diacritics=1")')
con.execute("INSERT INTO lugares_fts(lugares_fts) VALUES('rebuild')")
con.commit()
con.execute("VACUUM")
q = "SELECT count(*) FROM lugares_fts WHERE lugares_fts MATCH ?"
print("Teste de busca 'sao pedro agua':", con.execute(q, ("sao pedro agua*",)).fetchone()[0])
con.close()
