"""manifest.json do pacote. Os arquivos vao para uma pasta por geracao, para nao trocar um download no meio."""
import datetime, hashlib, os
from comum import *

pacote = os.environ["PACOTE"]
agora = datetime.datetime.now(datetime.timezone.utc)
pasta = f"{pacote}/{agora:%Y%m%d}-{os.environ.get('GITHUB_RUN_NUMBER', '0')}"
arquivos = []
for nome in ("trajeto.pmtiles", "valhalla_tiles.tar", "lugares.sqlite", "postos.json", "radares.json", "precos_anp.json"):
    p = saida(nome)
    if not os.path.exists(p):
        if nome == "precos_anp.json":
            continue
        raise SystemExit("faltou o arquivo " + nome)
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    # precos_anp.json fica na raiz, junto do manifest
    destino = nome if nome == "precos_anp.json" else f"{pasta}/{nome}"
    arquivos.append({"nome": nome, "caminho": destino, "tamanho": os.path.getsize(p), "sha256": h.hexdigest()})

data_dados = open(caminho("data_dados.txt"), encoding="utf-8").read().strip()
total = sum(a["tamanho"] for a in arquivos)
gravar_json(saida("manifest.json"), {
    "versao": 1,
    "gerado_em": agora.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "pacotes": [{
        "id": pacote,
        "nome": "Parauapebas – Morros",
        "data_dados": data_dados,
        "valhalla_versao": "3.9.2",
        "valhalla_commit": os.environ["VALHALLA_COMMIT"],
        "bbox": [float(x) for x in os.environ["BBOX"].split(",")],
        "tamanho_total": total,
        "arquivos": arquivos,
    }],
})
with open(caminho("pasta.txt"), "w") as f:
    f.write(pasta)
linhas = ["\n## Arquivos gerados"]
linhas += [f"- {a['nome']}: {a['tamanho']} bytes ({a['tamanho'] / 1048576:.1f} MB)" for a in arquivos]
linhas.append(f"- Total: {total / 1048576:.1f} MB; dados de {data_dados}")
print("\n".join(linhas))
with open(caminho("resumo.md"), "a", encoding="utf-8") as f:
    f.write("\n".join(linhas) + "\n")
