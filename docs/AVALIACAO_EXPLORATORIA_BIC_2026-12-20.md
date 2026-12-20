# Avaliação exploratória E4 — BIC de P1 e reparos LAEA

20/12/2026. Base: main `68eb84fb` (PR #63 integrada). Oito eventos de
desenvolvimento já fornecidos pelo pesquisador; não são uma amostra
independente E5. Nenhuma reaquisição GEE ou alteração do P1/P2 publicado.
Não se propõe um limiar físico, uma segmentação oficial ou uma substituição
dos reparos em produção.

## D-012 — comparação temporal

A rotina independente `burngeoflow.analises.segmentacao_bic_retro` usa
a área acumulada P1 (`total_km2`, integral WGS84), com dias decorridos
desde a primeira observação. P2 não participa do ajuste. Para cada partição
admissível, compara regressão linear por trechos contínua (hinges nos
dias de quebra) e regressões dos trechos com interceptos independentes.
O modelo sem quebra, idêntico nas duas famílias, é avaliado uma vez.
Quebra na primeira observação do trecho seguinte; a duração de um trecho
é a distância temporal entre sua primeira e última observações.
Não se impõe monotonicidade às tendências exploratórias.

Hipótese inicial: erros gaussianos independentes, variância comum
desconhecida. O BIC usa SSE sem piso, variância MLE SSE/n, verossimilhança
completa, k=2m+3 ou k=3m+3 (inclusive a variância e m quebras estimadas),
e penalização k ln(n). Candidatos com n ≤ k ou posto insuficiente não
são comparáveis. Variância nula ou resíduo indistinguível do erro
numérico de MMQ torna a comparação inconclusiva; não se atribui BIC
artificial. O modelo nulo permanece como referência mesmo se não houver
segmentação admissível. O limite operacional aborta toda a comparação
se excedido, sem selecionar sobre uma busca truncada.

### Cenários exploratórios, não parâmetros aprovados

| Cenário | Observações mínimas por segmento | Duração mínima em dias | Máximo de quebras |
|---|---:|---:|---:|
| A | 7 | 0 | 2 |
| B | 5 | 7 | 2 |
| C | 9 | 14 | 2 |
| D | 7 | 0 | 1 |

A usa as restrições históricas de observações e número de fases como
referência experimental, mas sem o piso de SSE e com as famílias acima.
B/C contrastam duração e amostragem; D testa o efeito do teto de quebras.
Todos pesquisam apenas datas observadas, sem interpolação.

Reprodução a partir de cada diretório de publicação (manifesto, série e
ZIP quando necessário):
```bash
python -m scripts.comparar_bic_p1 PUBLICACAO --min-observacoes 7 --min-dias 0 --max-quebras 2 > bic-A.json
```
O JSON guarda a assinatura SHA-256 da série, os candidatos completos
(n, k, SSE, log-verossimilhança e BIC quando comparáveis), o selecionado,
inclinações em km²/dia (não velocidades físicas), resíduos e transições
P2 que cruzam as quebras. A série é verificada contra o manifesto ou o
ZIP da publicação histórica.

### Resultados

C = contínuo; I = interceptos independentes; N = modelo nulo; NA =
insuficiente. Datas ISO (2020 nos casos abaixo). ΔBIC = BIC nulo menos
BIC do vencedor do cenário. Correlação r de resíduos de observações
consecutivas (não de lag fixo em dias quando o calendário é irregular).

| ID | n | Cenário | Candidatos | Família | Quebras | ΔBIC | r | P2 cruza |
|---|---:|---|---:|---|---|---:|---:|---:|
| 24194371 | 128 | A | 12003 | C | 2020-08-15, 2020-10-05 | 353.18 | 0.939 | 2 |
| 24194371 | 128 | B | 11571 | C | 2020-08-15, 2020-10-05 | 353.18 | 0.939 | 2 |
| 24194371 | 128 | C | 7511 | C | 2020-08-15, 2020-10-05 | 353.18 | 0.939 | 2 |
| 24194371 | 128 | D | 231 | I | 2020-09-12 | 149.29 | 0.899 | 1 |
| 24194951 | 35 | A | 285 | I | 2020-08-08, 2020-08-22 | 73.70 | 0.286 | 2 |
| 24194951 | 35 | B | 255 | I | 2020-08-07, 2020-08-22 | 76.98 | 0.246 | 2 |
| 24194951 | 35 | C | 17 | I | 2020-08-17 | 43.44 | 0.505 | 1 |
| 24194951 | 35 | D | 45 | C | 2020-08-23 | 47.60 | 0.622 | 1 |
| 24340828 | 57 | A | 1495 | C | 2020-09-03, 2020-09-13 | 174.65 | 0.713 | 2 |
| 24340828 | 57 | B | 1511 | C | 2020-09-03, 2020-09-13 | 174.65 | 0.713 | 2 |
| 24340828 | 57 | C | 373 | I | 2020-08-31, 2020-09-15 | 162.40 | 0.593 | 2 |
| 24340828 | 57 | D | 89 | I | 2020-09-11 | 100.42 | 0.779 | 1 |
| 24478568 | 38 | A | 393 | I | 2020-09-27, 2020-10-04 | 137.78 | 0.073 | 2 |
| 24478568 | 38 | B | 373 | I | 2020-09-27, 2020-10-05 | 132.11 | 0.056 | 2 |
| 24478568 | 38 | C | 25 | I | 2020-09-28 | 46.39 | 0.333 | 1 |
| 24478568 | 38 | D | 51 | I | 2020-09-28 | 46.39 | 0.333 | 1 |
| 24612885 | 8 | A | 1 | N | — | 0.00 | 0.395 | 0 |
| 24612885 | 8 | B | 1 | N | — | 0.00 | 0.395 | 0 |
| 24612885 | 8 | C | 1 | N | — | 0.00 | 0.395 | 0 |
| 24612885 | 8 | D | 1 | N | — | 0.00 | 0.395 | 0 |
| 24613294 | 16 | A | 7 | I | 2020-10-11 | 19.38 | 0.442 | 1 |
| 24613294 | 16 | B | 5 | I | 2020-10-11 | 19.38 | 0.442 | 1 |
| 24613294 | 16 | C | 1 | N | — | 0.00 | 0.809 | 0 |
| 24613294 | 16 | D | 7 | I | 2020-10-11 | 19.38 | 0.442 | 1 |
| 24777162 | 1 | A | — | NA | — | — | — | 0 |
| 24777162 | 1 | B | — | NA | — | — | — | 0 |
| 24777162 | 1 | C | — | NA | — | — | — | 0 |
| 24777162 | 1 | D | — | NA | — | — | — | 0 |
| 24777166 | 1 | A | — | NA | — | — | — | 0 |
| 24777166 | 1 | B | — | NA | — | — | — | 0 |
| 24777166 | 1 | C | — | NA | — | — | — | 0 |
| 24777166 | 1 | D | — | NA | — | — | — | 0 |

Os oito IDs completaram os quatro cenários (32 comparações, oito
inaplicáveis por data única). Cinco dos seis eventos multitemporais
tiveram quebra em A. O evento de oito observações não permite divisão
nos cenários considerados; seleção do nulo nesse caso não demonstra
ausência de mudança. A restrição C também impede dividir a série de 16
observações. 24194371 é estável entre A/B/C (15/08 e 05/10), mas D muda
a família e a data; 24340828 é estável em A/B e muda família/datas em C/D.
A correlação de resíduos de 24194371 (0,939) e 24340828 (0,713) em A
é evidência descritiva contra assumir independência sem investigação.
Os ganhos de BIC não são evidência confirmatória de fases físicas;
a acumulação induz dependência temporal. Não usar esses cortes como
verdade de campo, nem ajustar por P2 para melhorar aparente concordância.

A próxima avaliação deve comparar erros que permitam dependência e
intervalos irregulares; definir família, restrições e regra para
intervalos cruzados antes de E5. O Atlas e o segmentador legado não
passam a usar silenciosamente estes candidatos.

## D-013/D-014 — sensibilidade quantitativa aos reparos

A auditoria anterior comparou as variantes poligonais linework e
structure dos 367 reparos após reprojeção LAEA; agora o script
`scripts/avaliar_sensibilidade_reparos.py` quantifica efeitos sobre
área, perímetro, SHAPE = P/(2 sqrt(pi A)) e razões temporais P2.
A variação relativa é 100 (structure-linework)/linework. Patches sem
reparo permanecem iguais. O script confere ID, projeção, conjunto de
reparos, ranks P2, correspondência numérica com métricas retro-3 e SHA
do P1 se presente na assinatura dos indicadores. Os JSONs locais
desta execução vieram do cálculo direto v3, sem assinatura embutida;
a comparação de SHA é marcada como não verificada nesses JSONs.
Não mede modificações em centroides, extremos, IGT ou vínculos.

```bash
python -m scripts.auditar_reparos_laea PUBLICACAO > reparos.json
python -m scripts.avaliar_sensibilidade_reparos reparos.json indicadores.json > sensibilidade.json
```

Máximo absoluto da variação relativa em cada conjunto (%), com sinal
da variação correspondente; as diferenças da ordem de 1e-13% são
arredondamento de ponto flutuante, não alteração física.
| ID | Reparos P1/P2 | Transições P2 tocadas | Δ área P1 | Δ forma P1 | Δ forma P2 | Δ razão de forma P2 |
|---|---:|---:|---:|---:|---:|---:|
| 24194371 | 269/106 | 106 | +2.16679e-06 | -28.1439 | -0.0410628 | -0.0410628 |
| 24194951 | 26/20 | 21 | +2.66283e-13 | +1.9394e-13 | +1.9394e-13 | +2.25085e-13 |
| 24340828 | 51/51 | 51 | -2.09673e-13 | +1.18788e-13 | +1.18788e-13 | +2.00864e-13 |
| 24478568 | 21/21 | 21 | -2.38039e-13 | +1.11318e-13 | +1.11318e-13 | -1.10157e-13 |
| 24612885 | 0/0 | 0 | — | — | — | — |
| 24613294 | 0/0 | 0 | — | — | — | — |
| 24777162 | 0/0 | 0 | — | — | — | — |
| 24777166 | 0/0 | 0 | — | — | — | — |

No maior evento, a maior variação absoluta relativa de área P1 é
2,167e-6%, enquanto a de perímetro e forma de um componente P1
secundário é 28,1439%. No P2, o máximo absoluto relativo de forma
e da razão temporal é 0,0410628%. A maior diferença absoluta de
perímetro registrada na auditoria anterior (2.784,854 m no dia
29/10/2020) não é a maior variação percentual. Área quase igual
não garante forma equivalente, principalmente nos patches menores.
198 posições P2 reparadas (de 367 no P1); 199 transições P2 tocam
ao menos uma posição reparada. Isso não significa alteração material
em todas elas. Não selecionar reparador de geometria somente pela
área, e não converter os máximos observados em limiares de aceitação.

## Situação dos critérios

- #46/#47: implementada e testada a comparação D-012 offline, mais a
  quantificação parcial de D-013/D-014. E4 continua aberto: modelo de
  erro, restrições, sensibilidade direcional e redundância não concluídos.
- #44: a auditoria de vínculos permanece válida para as geometrias
  publicadas; o efeito de reparos sobre métricas LAEA não redefine P1.
- #48: nenhuma validação E5 independente alegada. Não há justificativa
  para solicitar novas exportações de desenvolvimento nesta etapa.
- Não houve substituição de resultados nem fechamento de issues.
