"""Procura a Estrada da Carne de Sol perto de Abel Figueiredo (PA)."""
import json
from comum import *

cidades = json.load(open(caminho("cidades.json"), encoding="utf-8"))
ref = next(((c["lat"], c["lon"]) for c in cidades if normalizar(c["nome"]) == "abel figueiredo"), (-4.95, -48.39))
ALVOS = ("carne de sol", "ricardo fernandes da silva")
vias = []
for f in exportar(caminho("trajeto.osm.pbf"), ["w/highway"], "estrada", "linestring"):
    t = f["properties"]
    nomes = " | ".join(normalizar(v) for k, v in t.items() if "name" in k)
    if not t.get("highway") or not any(a in nomes for a in ALVOS):
        continue
    p = pontos(f["geometry"])
    if min(km(ref, x) for x in p) > 60:
        continue
    vias.append({"id": f.get("id"), "nome": t.get("name", ""), "highway": t["highway"],
                 "surface": t.get("surface", "(sem informacao)"),
                 "km": sum(km(a, b) for a, b in zip(p, p[1:])), "pontos": p})

TERRA = ("unpaved", "dirt", "ground", "earth", "gravel", "fine_gravel", "compacted", "sand", "mud")
avisos, linhas = [], []
if not vias:
    avisos.append("Estrada da Carne de Sol NAO ENCONTRADA no OpenStreetMap")
for v in vias:
    linhas.append(f"- {v['nome']} (way {v['id']}): highway={v['highway']}, surface={v['surface']}, {v['km']:.2f} km")
    if v["surface"] in TERRA or v["highway"] == "track":
        avisos.append(f"Estrada da Carne de Sol como estrada de terra: {v['id']} surface={v['surface']}")
texto = "Estrada da Carne de Sol: " + (f"ENCONTRADA ({len(vias)} trechos, {sum(v['km'] for v in vias):.2f} km)"
                                      if vias else "NAO ENCONTRADA")
print(texto, *linhas, sep="\n")
for a in avisos:
    print("::warning::" + a)
gravar_json(caminho("estrada.json"), vias)
with open(caminho("resumo.md"), "a", encoding="utf-8") as f:
    f.write("\n## " + texto + "\n" + "\n".join(linhas) + "\n")
    f.writelines(f"\n> **AVISO: {a}**\n" for a in avisos)
