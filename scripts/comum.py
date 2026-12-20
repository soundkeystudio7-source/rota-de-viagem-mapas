"""Funcoes usadas pelos scripts (so biblioteca padrao)."""
import json, math, os, subprocess, unicodedata

WORK = os.environ["WORK"]
OUT = os.environ["OUT"]


def caminho(nome):
    return os.path.join(WORK, nome)


def saida(nome):
    return os.path.join(OUT, nome)


def normalizar(texto):
    s = unicodedata.normalize("NFKD", texto or "")
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).lower().split())


def km(a, b):
    """Distancia em km entre (lat, lon)."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    x = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(x))


def exportar(entrada, filtros, nome, tipos=None):
    """osmium tags-filter + export; devolve as feicoes GeoJSON uma a uma."""
    pbf, seq = caminho(nome + ".osm.pbf"), caminho(nome + ".geojsonseq")
    subprocess.run(["osmium", "tags-filter", entrada, *filtros, "-o", pbf, "--overwrite"], check=True)
    cmd = ["osmium", "export", pbf, "-f", "geojsonseq", "--add-unique-id=type_id", "-o", seq, "--overwrite"]
    if tipos:
        cmd.append("--geometry-types=" + tipos)
    subprocess.run(cmd, check=True)
    with open(seq, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip("\x1e\r\n ")
            if linha:
                yield json.loads(linha)
    os.remove(pbf)
    os.remove(seq)


def pontos(geom):
    """Todos os vertices como (lat, lon)."""
    def andar(c):
        if isinstance(c[0], (int, float)):
            yield (c[1], c[0])
        else:
            for x in c:
                yield from andar(x)
    return list(andar(geom["coordinates"]))


def centro(geom):
    p = pontos(geom)
    if geom["type"] == "LineString":
        return p[len(p) // 2]
    return ((min(a for a, _ in p) + max(a for a, _ in p)) / 2,
            (min(o for _, o in p) + max(o for _, o in p)) / 2)


def gravar_json(nome, dados):
    with open(nome, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
