# O que TR e IGT descrevem nos oito incêndios

Avaliação exploratória de 20/12/2026, produtos retrospectivos v3. A unidade
é o intervalo observado de cada evento. Os oito IDs participaram do
desenvolvimento. Esta análise não estima comportamento físico da frente
de fogo nem substitui a amostra independente.

## Direções e casos indisponíveis

Dos 276 intervalos P1, três antecedem o primeiro par P2 do 24194371.
Dos 273 pares P2 restantes, cinco não têm ganho geométrico. Há 268
comparações de direção. Os dois incêndios de uma data não geram pares.
Os ângulos são medidos no sentido horário desde o norte e comparados
pelo menor arco absoluto. As estatísticas abaixo estão em graus.
TR usa o deslocamento do centroide. IGT usa a resultante dos vetores
unitários orientados para os centroides dos incrementos, ponderados
pelas respectivas áreas.

| Evento | Pares válidos | Mediana | P90 | Máxima |
|---|---:|---:|---:|---:|
| 24194371 | 123 | 3,66 | 29,78 | 158,60 |
| 24194951 | 32 | 1,31 | 5,85 | 42,46 |
| 24340828 | 55 | 1,66 | 7,47 | 18,54 |
| 24478568 | 37 | 0,79 | 8,10 | 23,21 |
| 24612885 | 7 | 5,82 | 19,86 | 29,94 |
| 24613294 | 14 | 1,60 | 12,02 | 16,89 |

Se a perda for nula, o deslocamento planar do centroide é o vetor até
o centroide do ganho multiplicado pela fração de ganho na área final.
Assim, os dois azimutes tendem a coincidir. A mediana da diferença
TR versus centroide do ganho ficou abaixo de 0,00013° em cada evento.
A direção IGT ponderada por área retira o comprimento de cada vetor
antes de somar e pode discordar fortemente. Em 27–28/08/2020 no
24194371, os 103 incrementos somavam 70,81 km² em LAEA. TR apontava
184,91° e o centroide do ganho 184,91°. A resultante IGT apontava
26,32° com concentração de 0,05094. A pequena resultante permite
grandes rotações. O deslocamento foi de apenas 47,8 m. Não interpretar
a diferença de 158,60° como inversão do fogo.

## Sensibilidade e diferenciação

- Cortes de concentração positiva, 1%, 5%, 10%, 25% e 50% deixam
  respectivamente 268, 268, 267, 265, 252 e 211 direções. O corte
  operacional de 1% não excluiu um ganho adicional neste lote. Não
  permite inferir que seja ótimo.
- Atribuir pesos iguais às partes muda a direção em até 171,97°.
  Omitir no cálculo experimental as partes abaixo de 0,1% do ganho
  altera até 3,55°. Abaixo de 1%, até 55,92°. Nenhuma parte foi
  removida dos produtos. Isso desaconselha simplificar automaticamente.
- O teste controlado mantém tempo, área, contagem, escala e cobertura
  constantes entre expansões espelhadas para leste e oeste. Área e
  concentração coincidem e a direção distingue 90° de 270°. Repetido
  nas escalas lineares 1, 100 e 1000. É uma demonstração de capacidade
  discriminante geométrica. A análise de [reparos e BIC](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md)
  cobre perturbações de projeção. Os resultados por evento separam
  intervalos com e sem convergência P1. Uma convergência em P1 não
  identifica por si só fusão na linhagem do P2.

## A concentração é recuperável a partir dos indicadores básicos?

Em cada evento com ao menos 24 concentrações definidas, dividimos
cronologicamente as observações válidas em quatro blocos de tamanhos
próximos. O mínimo deixa seis observações por bloco. Para os blocos 3 e
4, usamos só os anteriores para ajuste, omitindo também a última linha
de treino para evitar compartilhar um extremo com o teste. Isso reduz
dependência imediata, sem eliminar autocorrelação. São reconstruções
contemporâneas, pois a linhagem P2 utiliza o último dia do evento.
Não se trata de previsão. Sem testes de significância.

Comparação com a média de treino e regressão ridge com penalidade
unitária fixa, intercepto livre e padronização só no treino. O modelo
P1 usa log1p da área anterior em km², da taxa de ganho em km²/dia e
da contagem de patches, dominância em % e dias de intervalo. A coluna
seguinte adiciona representatividade P2 e a última acrescenta log1p
do deslocamento do centroide em km/dia e variação de forma. A duração
e a escala são tratadas por evento, com intervalos explícitos.
O erro absoluto médio é adimensional. Menor é melhor.

| ID | Teste | Média | P1 | + representatividade | + TR e forma |
|---|---:|---:|---:|---:|---:|
| 24194371 | 61 | 0,290 | 0,246 | 0,233 | 0,200 |
| 24194951 | 16 | 0,244 | 0,333 | 0,333 | 0,318 |
| 24340828 | 27 | 0,220 | 0,209 | 0,210 | 0,164 |
| 24478568 | 18 | 0,194 | 0,163 | 0,163 | 0,189 |

O modelo ampliado melhorou sobre P1 nos dois casos principais.
No 24194951 nem superou a média de treino e no 24478568 perdeu para
P1. Não há base para eleger um pacote universal, descartar a concentração
como redundante ou transformar o corte em critério confirmatório.
Indicadores sem direção devem manter o motivo da ausência. Interpretar
direção junto com concentração, deslocamento, área incorporada e
representatividade. A comparação com o artigo original de IGT segue
separada em #46.

## Reprodução

```bash
python -m scripts.avaliar_tr_igt_retro PASTA1/indicadores-retro-3/indicadores.json PASTA2/indicadores-retro-3/indicadores.json
python -m unittest discover -s tests -p 'test_avaliacao_tr_igt.py'
```

Passe um JSON por evento, com os oito IDs da
[regressão](HOMOLOGACAO_RETOMADA.md). O cálculo publicado usou as
geometrias originais com os [hashes v3](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md).
A tolerância de 10⁻⁸ grau do comparador verifica apenas o arredondamento
da reconstrução de vetores exportados em km². Não altera a direção publicada.
