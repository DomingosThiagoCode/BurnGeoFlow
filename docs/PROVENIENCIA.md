# Proveniência científica

O código científico do BurnGeoFlow foi inicialmente desenvolvido no projeto
[CDG_incendio](https://github.com/DomingosThiagoCode/CDG_incendio)
e migrado para um pacote Python com responsabilidades modulares.

- TR: trajetórias representativas do centroide e dos extremos N/S/L/O,
  adaptadas do método de Priscila Backes de Oliveira (IME, 2024).
- IGT: incrementos geométricos temporais por diferença de regiões;
  referência metodológica: Barbosa e Oliveira (2022).
- P1: análise das componentes de áreas queimadas acumuladas.
- P2: região principal selecionada por continuidade geométrica.
- Dados: JRC/GWIS GlobFire v2, derivados do MODIS MCD64A1.

O código original de experimentação (JavaScript GEE e SQLs PostGIS)
permanece disponível no CDG_incendio para rastreabilidade, mas não é
dependência do produto computacional.

A interpretação dos indicadores está restrita à evolução geométrica das
áreas queimadas; testes internos não equivalem à validação de campo.

## Portabilidade da aquisição

A geração Python aplica as decisões do JavaScript no CDG_incendio:
união acumulada por IDate, componentes classificados por área e P2
selecionado pela maior sobreposição com a observação anterior, com
fallback por distância. O processamento não representa movimento
físico da frente de fogo. A equivalência numérica e geométrica com
a exportação histórica requer teste autenticado, ainda não realizado.

O arquivo `aquisicao_<ID>.json` registra a assinatura da aquisição e o
caminho do diagnóstico. Em uma publicação ou revalidação local, o
`brutos_gee/diagnostico_geometrias.json` registra o SHA-256 de cada
GeoJSON bruto e, após a validação, dos produtos publicados. Esses hashes
permitem verificar os arquivos usados e comparar os produtos entre execuções.
Ao revalidar com `--origem brutos`, o pipeline verifica as assinaturas já
registradas antes de publicar produtos. Uma divergência preserva os arquivos
e o diagnóstico anterior para investigação. Uma cópia legada sem diagnóstico
assinado recebe seu primeiro registro de integridade na revalidação local.

Na aquisição GEE, o cache paginado registra a assinatura da consulta e o
token de entrada de cada página. Uma página só é gravada após a validação
da resposta, das feições, do token de saída e do limite de feições. Na
retomada, o cache é verificado novamente. Em caso de incompatibilidade
ou corrupção, a aquisição informa a página afetada e preserva o arquivo
para investigação.
