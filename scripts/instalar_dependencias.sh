#!/usr/bin/env bash
# Usa o script oficial de dependencias do Valhalla (mesmo commit), sem o prime_server.
set -euo pipefail
curl -fsSL "https://raw.githubusercontent.com/valhalla/valhalla/$VALHALLA_COMMIT/scripts/install-linux-deps.sh" -o "$WORK/install-linux-deps.sh"
bash "$WORK/install-linux-deps.sh" --no-prime-server > "$WORK/apt.log" 2>&1 || { tail -50 "$WORK/apt.log"; exit 1; }
osmium --version | head -1
df -h /
