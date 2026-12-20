"""precos_anp.json: preco medio por municipio do trajeto (levantamento semanal da ANP)."""
import datetime, io, json, os, re, urllib.request, zipfile
import xml.etree.ElementTree as ET
from comum import *

PAGINA = ("https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/"
          "levantamento-de-precos-de-combustiveis-ultimas-semanas-pesquisadas")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
UF = {"PARA": "PA", "MARANHAO": "MA", "TOCANTINS": "TO", "PIAUI": "PI"}
PRODUTOS = {"gasolina comum": "gasolina", "gasolina aditivada": "gasolina_aditivada",
            "etanol hidratado": "etanol", "oleo diesel": "diesel", "oleo diesel s10": "diesel_s10", "gnv": "gnv"}


def baixar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (gerador de mapas)"})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except Exception:
            if tentativa == 2:
                raise


def linhas_municipios(dados):
    z = zipfile.ZipFile(io.BytesIO(dados))
    textos = []
    if "xl/sharedStrings.xml" in z.namelist():
        textos = ["".join(t.text or "" for t in si.iter(NS + "t"))
                  for si in ET.fromstring(z.read("xl/sharedStrings.xml"))]
    nomes = [s.get("name") for s in ET.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet")]
    i = next(i for i, n in enumerate(nomes) if "MUNIC" in n.upper())
    for row in ET.fromstring(z.read(f"xl/worksheets/sheet{i + 1}.xml")).iter(NS + "row"):
        linha = []
        for c in row:
            v = c.find(NS + "v")
            if v is None:
                linha.append("".join(t.text or "" for t in c.iter(NS + "t")))
            else:
                linha.append(textos[int(v.text)] if c.get("t") == "s" else v.text)
        yield linha


def data(serial):
    return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(serial)))).isoformat()


def gerar():
    html = baixar(PAGINA).decode("utf-8", "replace")
    links = re.findall(r'href="(https://[^"]*resumo_semanal_lpc[^"]*\.xlsx)"', html)
    if not links:
        raise RuntimeError("link do resumo semanal nao encontrado na pagina da ANP")
    link = max(links, key=lambda u: re.sub(r"\D", "", u.rsplit("/", 1)[1]))
    cidades = json.load(open(caminho("cidades.json"), encoding="utf-8"))
    do_trajeto = {(c["uf"], normalizar(c["nome"])): c["nome"] for c in cidades}
    municipios, inicio, fim, cab = {}, None, None, None
    for l in linhas_municipios(baixar(link)):
        if cab is None:
            if l and l[0] == "DATA INICIAL":
                cab = {normalizar(n): i for i, n in enumerate(l)}
            continue
        uf = UF.get(normalizar(l[cab["estado"]]).upper())
        chave = (uf, normalizar(l[cab["municipio"]]))
        produto = PRODUTOS.get(normalizar(l[cab["produto"]]))
        if chave not in do_trajeto or not produto:
            continue
        inicio, fim = data(l[cab["data inicial"]]), data(l[cab["data final"]])
        m = municipios.setdefault(chave, {"municipio": do_trajeto[chave], "uf": uf, "precos": {}})
        m["precos"][produto] = round(float(l[cab["preco medio revenda"]]), 3)
    if not municipios:
        raise RuntimeError("nenhum municipio do trajeto na planilha da ANP")
    gravar_json(saida("precos_anp.json"), {"levantamento_inicio": inicio, "levantamento_fim": fim,
                                           "fonte": link, "municipios": list(municipios.values())})
    print(f"ANP {inicio} a {fim}:", ", ".join(f"{m['municipio']}-{m['uf']}" for m in municipios.values()))


try:
    gerar()
except Exception as e:
    print(f"::warning::Nao foi possivel atualizar os precos da ANP: {e}")
    try:
        dados = baixar(os.environ["URL_PUBLICA"] + "/precos_anp.json")
        open(saida("precos_anp.json"), "wb").write(dados)
        print("Mantido o precos_anp.json anterior.")
    except Exception:
        print("::warning::Sem precos_anp.json nesta geracao.")
