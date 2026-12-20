"""Duas rotas de carro com o Valhalla compilado, lendo o proprio valhalla_tiles.tar."""
import json, math, os, subprocess
from comum import *

V = os.path.expanduser("~/valhalla-instalado")
env = dict(os.environ, LD_LIBRARY_PATH=V + "/lib")
cidades = json.load(open(caminho("cidades.json"), encoding="utf-8"))
estrada = json.load(open(caminho("estrada.json"), encoding="utf-8"))


def cidade(nome, uf):
    c = next((c for c in cidades if normalizar(c["nome"]) == normalizar(nome) and c["uf"] == uf), None)
    if not c:
        raise SystemExit(f"cidade {nome}-{uf} nao encontrada no recorte")
    return c["lat"], c["lon"]


def decodificar(s):
    i, lat, lon, pts = 0, 0, 0, []
    while i < len(s):
        d = []
        for _ in range(2):
            desl, res = 0, 0
            while True:
                b = ord(s[i]) - 63
                i += 1
                res |= (b & 31) << desl
                desl += 5
                if b < 32:
                    break
            d.append(~(res >> 1) if res & 1 else res >> 1)
        lat, lon = lat + d[0], lon + d[1]
        pts.append((lat / 1e6, lon / 1e6))
    return pts


def dist_segmento(p, a, b):
    k = math.cos(math.radians(p[0]))
    ax, ay = (a[1] - p[1]) * k * 111320, (a[0] - p[0]) * 111320
    bx, by = (b[1] - p[1]) * k * 111320, (b[0] - p[0]) * 111320
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy))) if dx or dy else 0
    return math.hypot(ax + t * dx, ay + t * dy)


def km_na_estrada(rota):
    """Quantos km da Estrada da Carne de Sol a rota acompanha (a menos de 25 m)."""
    total = 0.0
    for via in estrada:
        p = via["pontos"]
        for a, b in zip(p, p[1:]):
            meio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if any(dist_segmento(meio, c, d) < 25 for c, d in zip(rota, rota[1:])
                   if min(abs(c[0] - meio[0]), abs(d[0] - meio[0])) < 0.3
                   and min(abs(c[1] - meio[1]), abs(d[1] - meio[1])) < 0.3):
                total += km(a, b)
    return total


def rota(origem, destino):
    pedido = {"locations": [{"lat": origem[0], "lon": origem[1]}, {"lat": destino[0], "lon": destino[1]}],
              "costing": "auto", "units": "kilometers"}
    r = subprocess.run([V + "/bin/valhalla_service", caminho("valhalla.json"), "route", json.dumps(pedido)],
                       env=env, capture_output=True, text=True)
    try:
        trip = json.JSONDecoder().raw_decode(r.stdout[r.stdout.index('{"trip"'):])[0]["trip"]
    except Exception:
        print(r.stdout[-2000:], r.stderr[-3000:])
        raise SystemExit("o Valhalla nao devolveu a rota")
    pts = [p for leg in trip["legs"] for p in decodificar(leg["shape"])]
    return trip["summary"]["length"], trip["summary"]["time"], pts


total_estrada = sum(v["km"] for v in estrada)
linhas = ["\n## Teste de rota"]
for nome, o, d in (("Abel Figueiredo (PA) a Sao Pedro da Agua Branca (MA)",
                    cidade("Abel Figueiredo", "PA"), cidade("São Pedro da Água Branca", "MA")),
                   ("Parauapebas (PA) a Morros (MA)", (-6.0675, -49.9022), (-2.8639, -44.0389))):
    dist, tempo, pts = rota(o, d)
    usado = km_na_estrada(pts)
    passou = "SIM" if usado > 0.5 else "NAO"
    l = (f"- {nome}: {dist:.1f} km, {int(tempo // 3600)}h{int(tempo % 3600 // 60):02d}; passou pela Estrada "
         f"da Carne de Sol: {passou} ({usado:.2f} de {total_estrada:.2f} km da via)")
    linhas.append(l)
    print(l)
    if passou == "NAO" and nome.startswith("Abel"):
        print("::warning::A rota Abel Figueiredo - Sao Pedro da Agua Branca NAO passou pela Estrada da Carne de Sol")
        linhas.append("\n> **AVISO: a rota curta nao passou pela Estrada da Carne de Sol**")
with open(caminho("resumo.md"), "a", encoding="utf-8") as f:
    f.write("\n".join(linhas) + "\n")
