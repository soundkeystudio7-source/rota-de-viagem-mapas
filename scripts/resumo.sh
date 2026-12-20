#!/usr/bin/env bash
INICIO=$(cat "$RUNNER_TEMP/disco_inicio")
PICO=$(sort -n "$RUNNER_TEMP/disco_amostras" | tail -1 | tr -d ' ')
{
  echo "# Mapas do Rota de Viagem"
  cat "$WORK/resumo.md" 2>/dev/null
  echo
  echo "## Disco"
  awk -v i="$INICIO" -v p="${PICO:-$INICIO}" 'BEGIN{printf "- Usado no inicio: %.1f GB; pico: %.1f GB; o job usou ate %.1f GB a mais\n", i/1e9, p/1e9, (p-i)/1e9}'
  echo '```'; df -h /; echo '```'
} | tee -a "$GITHUB_STEP_SUMMARY"
