# Proveniência científica

O código científico do BurnGeoFlow foi inicialmente desenvolvido no projeto
[CDG_incendio](https://github.com/DomingosThiagoCode/CDG_incendio)
e migrado para um pacote Python com responsabilidades modulares.

- TR: trajetórias representativas do centroide e dos extremos N/S/L/O,
  adaptadas do método de Priscila Backes de Oliveira (IME, 2024).
- IGT: incrementos geométricos temporais por diferença de regiões;
  referência metodológica: Barbosa e Oliveira (2022).
- P1: análise das componentes de áreas queimadas acumuladas.
- P2 retrospectivo parte do maior componente final e seleciona um ancestral por área positiva nas observações anteriores. A linhagem termina se a interseção positiva faltar.
- Dados: JRC/GWIS GlobFire v2, derivados do MODIS MCD64A1.

### Origem dos SQLs e implementação dos cálculos

O estudo do furacão Beryl, de Priscila Backes de Oliveira, usou SQL e PostGIS. Os três arquivos originais do [projeto Trajetoria-furacao](https://github.com/Priscila-IME/Trajetoria-furacao) foram identificados pelos mesmos hashes de objetos Git registrados no [inventário histórico do CDG_incendio](https://github.com/DomingosThiagoCode/CDG_incendio/blob/323d1d07598f436b7f6347dec027b8318e9f6fb1/sql/README.md).

| Original | Função no estudo de referência | Objeto Git |
|---|---|---|
| `20240822 vertices.sql` | Vértices extremos e centroide | `4af62be9da521d17987c5949ef8141be08b52848` |
| `20240823criatraj.sql` | Cinco linhas de trajetória | `e41a920bdf7cf950799b91164e9ebaa48937f3ce` |
| `20240823 metricas.sql` | Distâncias, azimutes e variações | `a644be8a5921837a04d88fa0dc641ec79c78c988` |

O CDG_incendio mantém [adaptações históricas em SQL](https://github.com/DomingosThiagoCode/CDG_incendio/blob/323d1d07598f436b7f6347dec027b8318e9f6fb1/docs/fechamento_etapa4.md). O processamento retrospectivo do BurnGeoFlow usa [trajetórias](../burngeoflow/analises/regioes_moveis.py), [incrementos](../burngeoflow/analises/incrementos.py) e [indicadores](../burngeoflow/analises/indicadores_patches.py) implementados em Python. Esse fluxo dispensa o servidor PostGIS e a execução dos SQLs de Beryl. O [download opcional do exemplo histórico](../burngeoflow/aquisicao/dados_referencia.py) usa dois GeoJSON do CDG e confere os hashes dos arquivos.

Os originais da orientadora são referências do método. Esta documentação registra autoria e localização. A escolha de uma licença para o código próprio é uma decisão separada da autorização para redistribuir SQLs de terceiros, artigos, mapas e dados.

A interpretação dos indicadores está restrita à evolução geométrica das
áreas queimadas; testes internos não equivalem à validação de campo.

## Aquisição de patches e rastreabilidade

Em `--patches`, o Earth Engine exporta o P1 acumulado. O código local agrupa contatos por borda ou vértice e reconstrói o P2 retrospectivamente. O [relatório de reprodução](HOMOLOGACAO_RETOMADA.md) registra a conferência das páginas e dos brutos. As convenções de TR e IGT constam da [auditoria das fórmulas](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md) e do [confronto com a Figura 3](CONFRONTO_IGT_E_BIC.md).

O diagnóstico de patches é `brutos_gee/diagnostico_geometrias_p1.json`. O arquivo de aquisição inclui dados do projeto de nuvem e caminhos locais. Mantenha esses arquivos fora de publicações públicas. As condições para uma distribuição ainda dependem de confirmação da titularidade do código migrado, termos dos dados e licença decidida pelos titulares.

## Fluxo histórico

A geração anterior aplica as decisões do JavaScript no CDG_incendio:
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

## Preparação da demonstração e da distribuição

Para reproduzir a demonstração do 24340828, abra `/apresentacao/` após iniciar o aplicativo. [As oito cenas](LANDING_SCROLLYTELLING.md) incluem o mapa acumulado e a animação do P2. Para inspecionar uma execução, abra o ID pelo Atlas e confira versão, assinatura e observações antes de interpretar trajetórias. O [guia de instalação em inglês](QUICKSTART_EN.md) e as [instruções em português](../README.md) cobrem o uso local e o GEE.

Exemplo de conferência do ZIP desse ID na versão retrospectiva completa, com base no [lote auditado](HOMOLOGACAO_RETOMADA.md).

| Arquivo | Conteúdo esperado |
|---|---|
| `P1_componentes_24340828.geojson` | 314 feições ao longo de 57 observações |
| `P2_regiao_movel_24340828.geojson` | 57 posições da linhagem selecionada |
| `serie.csv` | 57 observações, com a identificação do P2 |
| `indicadores-retro-3/indicadores.json` | 285 pontos representativos e 56 intervalos P2 |
| `manifesto.json` | Identidade, versões e hashes dos insumos e produtos |

Antes de um release, vincular a revisão exata do código e o CI, registrar os resultados de novos eventos e os casos negativos, conferir os termos dos dados e as autorizações dos titulares do código e dos materiais migrados. Separar os arquivos de demonstração autorizados dos insumos de pesquisa. Excluir credenciais, caminhos locais, caches, logs, execuções do operador e cópias de publicações acadêmicas. A documentação de fontes não concede permissão de redistribuição.

### Texto técnico proposto para divulgação, sem publicação externa

> O BurnGeoFlow acompanha como a área queimada mapeada pelo GlobFire se acumula no tempo. No incêndio 24340828, o mapa percorre 57 observações e mostra como a maior mancha final se formou. O programa distingue a superfície recém-observada de áreas que já apareciam em outras manchas antes de uma fusão. Em oito casos de desenvolvimento, verificamos a reprodução dos cálculos e encontramos limites para interpretar direções e dividir as séries em fases. Em um piloto com 12 novos incêndios, 158 de 163 intervalos permitiram comparar direções. Só três eventos ofereceram observações suficientes para testar o que o movimento e a forma acrescentam. A melhora média dependeu de um desses casos. Na [confirmação interna](RESULTADOS_E5.md), 11 de 16 outros incêndios permitiram o teste. Em dez, o movimento e a forma ajudaram a reconstruir a concentração direcional frente às métricas do evento e à participação da mancha principal. O erro médio ficou praticamente igual ao da média histórica de treino. As trajetórias descrevem mudanças nos polígonos observados. A velocidade da frente de fogo exige outras medições.
