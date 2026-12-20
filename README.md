# rota-de-viagem-mapas

Gera os mapas offline do app "Rota de Viagem" (pacote `parauapebas-morros`) no GitHub Actions e envia ao Cloudflare R2.
Este repositório só tem scripts: nunca chaves, dados pessoais nem código do app.

## Como rodar
Aba **Actions** > **Gerar mapas** > **Run workflow**. Também roda sozinho no dia 1 de cada mês (06:00 UTC).
Segredos: `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`. Variável: `R2_BUCKET`.

O GitHub desliga o agendamento de repositório público depois de 60 dias sem nenhum commit; se isso acontecer, reative na aba Actions.

## Versões
| Peça | Versão |
|---|---|
| valhalla-mobile | 0.6.6 |
| Valhalla (submódulo `src/valhalla` nessa tag) | 3.9.2, commit `a919bb6b64d61d12f79ea5466d5cf599a39714ad` |
| protomaps/basemaps | commit `42ffaaa4a85a41bfcb23e43cc0f5b492a5eca123` |
| Java | 21 (Temurin) |

## O que sai
Endereço público: `https://pub-23b0651389724b18bb8ad11e426e4713.r2.dev`

- `manifest.json` (raiz): data dos dados, commit do Valhalla e, para cada arquivo, `nome`, `caminho` (relativo ao endereço público), `tamanho` e `sha256`.
- `precos_anp.json` (raiz): preço médio por município e combustível (levantamento semanal da ANP).
- `parauapebas-morros/<data>-<execução>/`: `trajeto.pmtiles`, `valhalla_tiles.tar`, `lugares.sqlite`, `postos.json`, `radares.json`.
  Fica guardada a geração atual e a anterior.

### Pacote de rotas
`valhalla_tiles.tar` é gerado com `valhalla_build_extract` (tar sem compressão, com `index.bin`).
No app, usar como `mjolnir.tile_extract` na configuração do valhalla-mobile. A confirmação no celular é o teste da etapa 3.

### lugares.sqlite
Tabela `lugares(id, tipo, nome, categoria, cidade, uf, lat, lon)`, com `tipo` = `cidade`, `bairro`, `rua` ou `ponto`.
Busca: tabela `lugares_fts` (FTS4, sem acentos): `SELECT l.* FROM lugares_fts f JOIN lugares l ON l.id = f.rowid WHERE lugares_fts MATCH 'sao pedro*'`.

## Anotações (decisões em pontos que a especificação não fixava)
- A chave do cache do Valhalla é o commit mais o sistema do runner, para não usar binário de outra versão do Ubuntu.
- Além do recorte, são extraídos do arquivo do Brasil os limites de país e estado (para a UF das cidades e os `admins` do Valhalla).
- "Municípios do trajeto" = municípios pesquisados pela ANP com cidade ou vila dentro do retângulo do recorte.
- Se o site da ANP falhar, fica o `precos_anp.json` anterior e o job mostra um aviso.
- Estilos, fontes e sprites do mapa (fim do item 2.3) ficam no app e não são gerados aqui.

## Dados e licenças
Mapa e rotas: © colaboradores do OpenStreetMap, ODbL. Preços: ANP (dados abertos).
Ferramentas: Valhalla (MIT), protomaps/basemaps (BSD), Planetiler (Apache 2.0).
