# Segunda auditoria técnica offline: linhagens, TR/IGT e reparos

Base: `main` em `b7d5b367a1105cee473860d255720577eb2623aa` (PR #62 integrada).
Esta revisão propõe `indicadores-retro-3`, sobre a mesma publicação
`patches-retro-1`. Não se readquiriu dado do GEE nem se alterou P1/P2.

## Repetibilidade local

Oito IDs foram recalculados na versão integrada `indicadores-retro-2` em
processos Python independentes e serializados por
`json.dumps(doc, sort_keys=True, ensure_ascii=False, allow_nan=False)`.
Todos os pares produziram o mesmo SHA-256. Para 24194371:
`284d2bc7cca5f2b8a32c8b284778108369538bb371ac6914174fb788d0752edd`,
365,6 e 361,2 segundos, pico RSS de aproximadamente 674 MiB.
Os demais sete hashes estão registrados na discussão da PR #62.
O ambiente local foi Python 3.12.16, Shapely 2.2.0/GEOS 3.14.1,
pyproj 3.8.0/PROJ 9.8.1. Isso não prova equivalência entre ambientes,
nem aquisição autenticada. A v3 registra essas versões nos derivados.

## Grafo completo, independente do índice de produção

O script `scripts/auditar_linhagens_retro.py` verifica se todas as partes
de cada componente publicado formam um grupo conectado (BFS por contato
real), enumera pares com caixas sobrepostas por força bruta, calcula
interseções WGS84 e compara cada vínculo e cada classificação com os
indicadores. Contato sem área não se torna ancestral. Compara ainda
soma e união das interseções em ambos os sentidos, registrando resíduos
sem aprovar qualquer limiar numérico.

| ID | Vínculos | Convergências | Divisões | Surgimentos sem sobreposição | Desaparecimentos |
|---|---:|---:|---:|---:|---:|
| 24194371 | 7535 | 506 | 1 | 2464 | 0 |
| 24194951 | 553 | 46 | 0 | 138 | 0 |
| 24340828 | 313 | 42 | 1 | 125 | 0 |
| 24478568 | 324 | 32 | 0 | 145 | 0 |
| 24612885 | 40 | 3 | 0 | 9 | 0 |
| 24613294 | 90 | 12 | 0 | 34 | 0 |
| 24777162 | 0 | 0 | 0 | 0 | 0 |
| 24777166 | 0 | 0 | 0 | 0 | 0 |

8.855 vínculos, 641 convergências, duas divisões e 2.915 surgimentos sem
sobreposição. Nenhuma divergência categórica nem grupo desconectado
encontrado. No evento maior o máximo de diferença numérica de área de
vínculo foi 0,00199725 m²; máximo de diferença soma/união dos vínculos
0,00026558 m². Não equivale a contagem de focos, ignições ou fusões
físicas. O grafo da v3 para 24194371 é idêntico ao da v2, incluindo todas
as classificações por transição.

## Indicadores e fórmulas

As pp. 34, 39–41 e 45 da dissertação de Priscila (2024), disponibilizada
pelo pesquisador, definem fator de forma circular, diferenças de
coordenadas, extensão absoluta da mudança entre extremos, razões
relativas, razão de áreas, assimetria e razão dos fatores de forma.
A v3 expõe, sem substituir os descritores existentes:

- `tr_razao_area_atual_anterior = A1/A0` e
  `tr_variacao_area_pct = 100 (A1/A0 - 1)`.
- `tr_razao_forma_atual_anterior = SHAPE1/SHAPE0`,
  preservando SHAPE = P/(2 sqrt(pi A)).
- `tr_extent_ns_km = abs(dN-dS)`,
  `tr_extent_lo_km = abs(dE-dO)`, onde dN/dS são deltas da coordenada y
  dos pontos TR, e dE/dO deltas de x, em LAEA. São medidas dos
  descritores TR, **não** a variação da caixa envolvente integral
  que permanece nas outras colunas.
- Os relativos de cada extremo dividem o deslocamento **com sinal da
  coordenada** pela extensão absoluta correspondente; norte/leste
  positivos no sistema projetado, sul/oeste negativos na expansão.
  `tr_assimetria_ns_lo = extent_ns/extent_lo`; denominador exatamente
  zero implica nulo, sem limiar criado para quase-zero.
- `representatividade_p2_pct` e `dominancia_maior_pct` em WGS84 na
  série, com ausência de P2 distinta de zero.
- Corrigida lacuna real: `igt_azimute_centroide_area_nova_graus` antes
  não era preenchido no Atlas atual, embora calculado no comparador
  histórico. Agora calcula a direção do centroide anterior ao da união
  da área geométrica ganha, separada do vetor ponderado dos componentes.
  Sem ganho/deslocamento, nulo. Mantém o limiar operacional preexistente
  de coincidência de pontos; não calibra a concentração direcional de 1%.
- Resíduos de fechamento IGT e soma de componentes passam a ser exportados.

A convenção atual/anterior foi explicitada para as duas razões, e
extremos TR usam a projeção LAEA atual; não se afirma identidade de
resultados com a aplicação ao furacão Beryl nem se estabelece seleção
confirmatória de indicadores. A interface de Forma oferece as novas
razões, extensões e assimetria, sem fabricar valores temporais em
eventos de data única. As razões relativas completas constam no CSV.

## Efeito dos reparos após reprojeção

A auditoria independente `scripts/auditar_reparos_laea.py` compara
linework e structure **apenas** quando a transformação do P1 válido
produz geometria inválida. Extrai e avalia as partes poligonais,
registra área/perímetro antes (referência numérica inválida), área,
perímetro, partes, conectividade e diferença simétrica das variantes.
Nenhuma variante é adotada pelo diagnóstico.

| ID | Reparos LAEA | Acima de 1 m² (limiar de revisão preexistente) | Maior diferença de área/referência (m²) |
|---|---:|---:|---:|
| 24194371 | 269 | 145 | 72,7106 |
| 24194951 | 26 | 0 | 0,9955 |
| 24340828 | 51 | 51 | 13,8856 |
| 24478568 | 21 | 8 | 18,6854 |
| Outros quatro | 0 | 0 | 0 |

Total de 367 reparos, dos quais 204 acima do limiar de revisão. Entre
todos os 367, 198 ocorreram em observações P2 (106 + 20 + 51 + 21).
Não houve grupos lógicos desconectados após linework nem variantes
inválidas no conjunto observado. O caso **24194371, 29/10/2020, rank 1
(P2)** exige atenção: diferença simétrica entre variantes de apenas
0,093784 m², mas perímetro de structure aproximadamente 2.784,854 m
menor que o de linework, e duas partes a menos (156 contra 158);
perímetro de linework ~18.932.474 m. Área próxima não garante
equivalência de perímetro/forma. Em 12/11/2020 rank 1 a diferença de
área entre reparo linework e referência inválida foi ~72,71 m².
Esses valores não justificam adotar structure ou calibrar tolerância;
D-013/014 ainda requerem avaliação dos efeitos e aprovação científica.
O P1/P2 publicado e os vínculos WGS84 não são alterados por reparos LAEA.

## Regressão e continuidade

Oito eventos completaram a v3; o maior obteve 124 transições P2,
125 posições, 7.535 vínculos, 123/124 direções do centroide do ganho
definidas, e erro máximo de fechamento IGT de 0,0000970662 m².
Esse cálculo foi executado offline sem reaquisição. Nove testes
sintéticos adicionais cobrem razões e sinais, degeneração, contato
por vértice, fusão/divisão, auditoria de vínculos, mutação de dados
durante cálculo e independência do rastreamento progressivo. Cache
retro-3 preserva retro-2; no cálculo novo a série é lida dos bytes
assinados e todos os hashes são reconferidos antes da publicação.

```bash
python -m scripts.auditar_linhagens_retro PUBLICACAO PUBLICACAO/indicadores-retro-3/indicadores.json
python -m scripts.auditar_reparos_laea PUBLICACAO
python -m unittest discover -s tests -p test_indicadores_retro_relativos.py -v
```

Na versão integrada anterior, o checklist técnico offline avança
pela validação independente do grafo e repetição dos oito IDs.
Para aprovar a v3, conferir o CI de seu HEAD. Continuam pendentes
a equivalência GEE/Windows, o protocolo BIC e seleção quantitativa
de indicadores, a calibração de tolerâncias/efeitos de reparo e E5.
Nenhum issue deve ser encerrado apenas por ausência de falhas no grafo.
