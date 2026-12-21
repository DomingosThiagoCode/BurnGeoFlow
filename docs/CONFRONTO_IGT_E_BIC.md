# Conferência da fonte IGT e sensibilidade dos produtos retrospectivos

20/12/2026 · D-005 a D-014 · oito eventos de desenvolvimento, sem aquisições adicionais.

## Movimento e diferença entre regiões

Fonte consultada na íntegra em seis páginas, com inspeção da Figura 3
na página 302 dos anais. Ivanildo Barbosa e Raquel Aparecida Abrahão
Costa e Oliveira (2022), [Modeling the dynamics of moving regions for knowledge discovery](https://urlib.net/ibi/8JMKD3MGPDW34P/487MBQ5),
pp. 299–304. O exemplar conferido tem SHA-256
`eb0734a317b4cd3744ced24bfa31d88af0160b676632475abe4373af49d39323`.
A íntegra e as ilustrações não são redistribuídas neste projeto.

Denotamos a observação anterior por A e a atual por B. A Figura 3
usa R1 e R2 para A e B, respectivamente.

| Referência | Implementação e decisão |
|---|---|
| §2, pp. 300–301 | O artigo debate centroides, caixas e trajetórias de pontos. O conjunto concreto de cinco descritores de BurnGeoFlow segue também [Oliveira e Barbosa, 2025](https://periodicos.utfpr.edu.br/rbgeo/article/view/19241). Os extremos do contorno não são vértices de uma caixa orientada. |
| Fig. 3a, p. 302 | O ganho G = B ∖ A é orientado do centroide de A ao centroide de G. A coluna correspondente é `igt_azimute_centroide_area_nova_graus`. |
| Fig. 3b | Cada parte poligonal de G recebe um vetor a partir do centroide de A. Para a perda L = A ∖ B o vetor parte do centroide da parte perdida e termina no centroide de A. `incrementos.csv` e `reducoes.csv` mantêm as direções individuais. |
| Fig. 3c | Uma translação ideal pode alinhar vetores de ganho e perda. Isso não demonstra deslocamento material em uma cicatriz acumulada. |
| §3, pp. 302–303 | Área e complexidade da forma são descritores por região. O índice circular vetorial adotado aqui é P/(2√(πA)), com perímetro e área em unidades coerentes. O artigo não determina essa normalização específica. |

**Ambiguidade textual.** Na explicação de 3b, a descrição da origem
do vetor de redução menciona polígonos de expansão. O parágrafo anterior
define as partes perdidas na diferença inversa, e as setas vermelhas
partem dessas partes e apontam para o centro anterior em 3b e 3c.
Adotamos esta leitura explícita. A descrição de 3c também repete
direções cardeais do caso anterior. O teste usa a geometria de uma
translação para verificar convergência, sem depender desses rótulos.
Os três casos são testados com retângulos de resultados conhecidos.

**Extensões do BurnGeoFlow.** Centroides em LAEA local, azimutes
geodésicos WGS84 em graus desde o norte, soma circular de vetores
unitários ponderados por área, concentração e cortes operacionais
são especificações da aplicação. A Figura 3 não define o peso das
partes ou o corte de 1%. Em D-005, G inclui área incorporada já queimada.
A parcela recém-observada é B ∖ união(P1 anterior), calculada em WGS84.
Ganho vazio, ausência de par ou direção indefinida não produzem norte
artificial. O painel separa concentração das partes de um intervalo
da concentração da rosácea de um período. A homogeneidade da região
e a correspondência entre observações são pressupostos do artigo.
A linhagem operacional não comprova intensidade homogênea do fogo.

## Sensibilidade aos reparos D-013/D-014

Mantivemos P2, sistema de referência e datas, substituindo apenas
`make_valid` linework por structure sem componentes colapsados nas
geometrias inválidas após reprojeção. Foram comparadas as 281 posições
com a publicação v3 e recalculados 199 intervalos tocados pelos 198
reparos de P2. Conferimos o SHA do arquivo P2 antes da comparação.

- Nenhum dos quatro extremos mudou de posição. O maior deslocamento
  do centroide foi 1,06 × 10⁻⁶ m. Nenhuma direção TR ou IGT ponderada
  mudou entre definida e indefinida.
- Maior diferença angular TR de 5,59 × 10⁻⁸ grau e IGT de 0,000351 grau.
  A maior diferença de área de ganho foi 0,07344 m².
- A quantidade de partes de ganho mudou em sete intervalos de 24194371,
  com finais em 21, 24, 27 e 29/08, 10/09, 29/10 e 02/11. Em 24/08 a
  alternativa gerou duas partes a menos. Nas outras datas, uma a menos.
  Os outros sete eventos não apresentaram esse efeito.
- A [sensibilidade da forma](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md)
  foi maior para componentes secundários de P1. Não comparar métodos
  somente pela área. O Atlas sinaliza revisão quando há reparo em LAEA,
  mesmo abaixo de 1 m², ou escolha residual de ancestral. O limiar de
  1 m² continua como sinal contábil adicional. Não se deduziu um raio
  de proximidade nem um limiar de equivalência destes máximos.

Critério de uso exploratório para a amostra seguinte: conservar as duas
versões de diagnóstico e os resultados originais. Destacar qualquer
mudança de topologia, número de partes, disponibilidade de direção ou
rank para inspeção antes de interpretar a medida afetada. Não trocar de
reparador em função do resultado. Ranking e vínculos são definidos
antes da projeção de análise. O experimento não os redefine.

## Dependência temporal D-012

Às famílias contínua e de interceptos independentes e ao modelo sem
quebras do [estudo inicial](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md)
adicionamos erros estacionários com correlação diária fixa ρ.
Para o intervalo de Δ dias entre observações, φ = ρ elevado a Δ.
O primeiro resíduo mantém variância σ². As inovações posteriores são
(eᵢ − φᵢ eᵢ₋₁)/√(1 − φᵢ²). Aplicamos a mesma transformação à resposta
e às colunas da matriz do modelo. A soma de quadrados transformada Q
fornece σ² = Q/n. A log-verossimilhança gaussiana maximizada é

```text
−½ { n [log(2π) + 1 + log(Q/n)] + Σ log(1 − φᵢ²) }.
```

A soma começa na segunda observação. O BIC é k log n − 2 log L.
Com m quebras, k = 2m+3 ou 3m+3 conforme a família, incluindo variância
e datas de mudança. ρ é fixado em cada cenário. Não se escolhe ρ pelo
melhor resultado. Estimá-lo nos dados exigiria outro modelo e contagem.
O teste independente constrói a matriz de covariância densa para datas
irregulares e verifica mínimos quadrados generalizados, determinante,
verossimilhança, SSE e BIC para as duas famílias e o modelo nulo.

Aplicamos os cenários de duração A, B, C e D da comparação anterior e
ρ = 0, 0,5 e 0,9 para contrastar independência, persistência moderada
e forte. Os cenários são análise de sensibilidade. Não se estimaram
parâmetros da combustão. P2 é alinhado somente depois da seleção P1.
Pares atravessando uma quebra recebem sinalização e não são atribuídos
integralmente a uma fase para comparação intrafase.

| Evento | A com ρ = 0 | A com ρ = 0,5 | A com ρ = 0,9 |
|---|---|---|---|
| 24194371 | C 15/08 e 05/10 | C 15/08 e 05/10 | C 14/08 e 05/10 |
| 24194951 | I 08/08 e 22/08 | I 08/08 e 23/08 | C 23/08 |
| 24340828 | C 03/09 e 13/09 | I 04/09 e 11/09 | I 04/09 e 11/09 |
| 24478568 | I 27/09 e 04/10 | I 27/09 e 04/10 | I 27/09 e 04/10 |
| 24613294 | I 11/10 | I 11/10 | C 11/10 |
| 24612885 | Apenas modelo nulo | Apenas modelo nulo | Apenas modelo nulo |
| 24777162 e 24777166 | Uma observação | Uma observação | Uma observação |

C indica modelo contínuo e I, interceptos independentes. Para relatar
estabilidade de data exigimos coincidência exata nos nove cruzamentos
de A/B/C com os três valores de ρ, incluindo concorrência com pelo menos
um modelo com quebra em cada ajuste. A resolução de comparação é a data
observada, sem faixa ajustada aos resultados. D é um controle separado
que limita a uma quebra. Em 96 cenários, 108.756 ajustes candidatos
contabilizados, incluindo repetições entre cenários. Os quatro eventos
mais longos tiveram ao menos uma mudança nas datas. Os quatro demais
não cobrem a comparação completa. **Nenhuma segmentação oficial foi
adotada.** Esta conclusão negativa evita exibir como fato no Atlas
uma fase dependente da hipótese de erro ou da duração mínima.

## Reprodução

```bash
python -m scripts.sensibilidade_direcional_p2 PUBLICACAO
python -m scripts.sensibilidade_bic_p1 PUBLICACAO
python -m scripts.comparar_bic_p1 PUBLICACAO --min-observacoes 7 --min-dias 0 --max-quebras 2 --rho-diario 0.9
python -m unittest discover -s tests -p 'test_modelo_erro_e_igt.py'
```

Usamos os oito diretórios regenerados com `--origem brutos`, conforme
a [homologação](HOMOLOGACAO_RETOMADA.md). O código da aplicação mantém
a linhagem e as fórmulas. A escolha confirmatória de indicadores,
de limiares físicos ou de uma regra definitiva requer estudo separado.
