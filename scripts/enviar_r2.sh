#!/usr/bin/env bash
# Envia so para o bucket deste app. O manifest.json vai por ultimo.
set -euo pipefail
[ "$R2_BUCKET" = "rota-de-viagem-mapas" ] || { echo "::error::bucket inesperado; nada enviado"; exit 1; }
export RCLONE_CONFIG_R2_ENDPOINT="https://${R2_ACCOUNT_ID}.r2.cloudflarestorage.com"
cd "$WORK"
curl -fsSL https://downloads.rclone.org/rclone-current-linux-amd64.zip -o rclone.zip
unzip -q -o -j rclone.zip '*/rclone' -d rclone-bin
RC="$WORK/rclone-bin/rclone"
B="r2:$R2_BUCKET"
PASTA=$(cat pasta.txt)
# a geracao que esta publicada agora fica guardada; as mais antigas sao apagadas
ANTERIOR=$(curl -fsSL "$URL_PUBLICA/manifest.json" 2>/dev/null \
  | python3 -c 'import json,sys,os;a=json.load(sys.stdin)["pacotes"][0]["arquivos"];print(os.path.dirname(a[0]["caminho"]))' 2>/dev/null || true)
ANTIGAS=$("$RC" lsf --dirs-only "$B/$PACOTE" | sed 's:/$::')
for d in $ANTIGAS; do
  if [ -n "$ANTERIOR" ] && [ "$PACOTE/$d" != "$ANTERIOR" ] && [ "$PACOTE/$d" != "$PASTA" ]; then
    "$RC" purge "$B/$PACOTE/$d"; echo "Apagada geracao antiga: $d"
  fi
done
NOVO=$(du -cb "$OUT"/* | tail -1 | cut -f1)
GUARDADO=$("$RC" size --json "$B" | python3 -c 'import json,sys;print(json.load(sys.stdin)["bytes"])')
if [ $((NOVO + GUARDADO)) -gt 5000000000 ]; then
  echo "::error::Passaria de 5 GB no R2 (novo $NOVO + guardado $GUARDADO bytes). Nada enviado."; exit 1
fi
"$RC" copy "$OUT" "$B/$PASTA" --exclude manifest.json --exclude precos_anp.json --stats-one-line --stats 30s
if [ -f "$OUT/precos_anp.json" ]; then "$RC" copyto "$OUT/precos_anp.json" "$B/precos_anp.json"; fi
"$RC" copyto "$OUT/manifest.json" "$B/manifest.json"
"$RC" size "$B"
# conferencia pelo endereco publico
python3 - <<'PY'
import hashlib, json, os, urllib.request
base = os.environ["URL_PUBLICA"]
def abrir(c):
    return urllib.request.urlopen(urllib.request.Request(f"{base}/{c}", headers={"User-Agent": "gerador-de-mapas"}), timeout=120)
m = json.load(abrir("manifest.json"))
for a in m["pacotes"][0]["arquivos"]:
    h = hashlib.sha256()
    with abrir(a["caminho"]) as r:
        for b in iter(lambda: r.read(1 << 20), b""):
            h.update(b)
    assert h.hexdigest() == a["sha256"], "SHA-256 nao confere: " + a["nome"]
    print("publico OK:", a["caminho"])
PY
echo "- Enviado ao R2 e conferido pelo endereco publico (pasta $PASTA)" >> resumo.md
