# Protocolo de regressão e avaliação exploratória TR/IGT

D-005 a D-012 e D-015, issues [#46](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/46) e [#47](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/47). As etapas abaixo distinguem as verificações de software, a avaliação exploratória e a validação em novos eventos.

## Regressão de software (E3)

| Caso controlado | Evidência esperada |
| --- | --- |
| Sem mudança entre observações | Distância e variação de área nulas; direção e concentração IGT indefinidas quando a expansão é vazia |
| Expansão uniforme com centro preservado | Centroide fixo, ganho de área sem perda e avanços de borda nos quatro sentidos; direção indefinida quando o vetor que a define é nulo |
| Expansão unilateral | Ganho de área igual à faixa adicionada, centroide deslocado no sentido da expansão e avanço na borda correspondente |
| Fusão com componente previamente queimado | Expansão bruta dividida em área nova observada e incorporação; a partição usa a união de P1 na observação anterior |
| Contração ou perda parcial | Área perdida explícita; perda não entra na área nova; variação líquida é ganho menos perda |
| Lacuna temporal ou começo tardio de P2 | Taxas divididas pelo tempo decorrido entre observações; campos anteriores ao início de P2 ausentes; apenas pares consecutivos de P2 têm balanço |
| Degeneração, contato sem área e ausência de ancestral | Geometria inválida sinalizada com contexto; contato temporal sem área não cria ancestral; ausência de indicador ou transição registrada |
| Perturbações e mudanças de escala | Registrar unidades, mudança esperada nas áreas e distâncias e estabilidade das razões adimensionais; expor sensibilidade a reparos, precisão e escolha de projeção |

Para o balanço em m², registrar expansão bruta, área nova, incorporação, perda,
variação líquida, área de P2 anterior fora de P1 e resíduo da partição. Verificar
a igualdade para geometrias simples com valores analíticos. Em dados reais,
guardar resíduos e contexto em vez de ajustar ou descartar valores para obter
fechamento. Executar a preparação experimental e seus testes direcionados:

```bash
python -m unittest discover -s tests -p 'test_integracao_v2.py' -v
python -m unittest discover -s tests -p 'test_balanco_expansao_p2.py' -v
python -m unittest discover -s tests -p 'test_descritores_geometricos.py' -v
```

A série experimental pode ser gerada a partir do diretório da versão,
contendo manifesto, estado, P1/P2 e balanço:

```bash
python -m burngeoflow.analises.integracao_v2 CAMINHO_DA_PASTA_VERSIONADA
```

Depois de estabilizar E2, reprocessar uma vez os casos de desenvolvimento
24340828 e 24194371 com os insumos locais verificados e saídas separadas por
metodologia. Por evento e etapa, registrar SHA-256 de entrada, origem,
versão de metodologia, esquema e código, datas e ranks selecionados,
resíduos e reparos, tempo e pico de memória, estado e SHA-256 de saída.
Comparar com a linha de base legada, atribuindo divergências às mudanças
de regra ou aos achados de topologia. Registrar o primeiro bloqueio com
data, rank e operação se a execução parar. Esses dois eventos são casos
de desenvolvimento usados para projetar e verificar a metodologia.

## Avaliação exploratória (E4)

A matriz abaixo propõe comparações antes de observar os resultados da v2.
Os critérios quantitativos de decisão exigem aprovação metodológica antes
de orientar a seleção confirmatória de indicadores.

| Critério | Comparação e registro |
| --- | --- |
| Interpretabilidade | Inventariar cada fórmula, fonte, unidades, geometrias de entrada, escala, denominador e condições em que é indefinida. Confrontar com casos de área, extremos, centróide, fusões e lacunas conhecidas. |
| Redundância | Comparar com área, incremento, contagem de componentes e representatividade obtidos de P1, além dos demais indicadores. Examinar associações e casos que discordam, respeitando dependência temporal e a natureza circular das direções. |
| Sensibilidade | Alterar um aspecto por vez em geometrias controladas. Documentar amplitude e sentido da resposta, incluindo os casos de resposta nula ou ambígua. |
| Robustez | Aplicar somente perturbações justificadas pela origem e precisão dos dados, registrando intensidade, método e efeitos em topologia, calendário e área. Relatar estabilidade de ordenação, variação e valores indefinidos. |
| Diferenciação | Contrastar padrões com tamanho, duração, distribuição de intervalos e representatividade semelhantes, usando casos sintéticos quando necessário para controlar esses fatores. Registrar sobreposição entre grupos e explicações alternativas. |

Comparar intervalos observados, explicitar o tempo decorrido e documentar
eventos e intervalos com fusão, perdas ou cobertura baixa. Guardar resultados
negativos e indisponíveis com o motivo. A avaliação deve usar a geometria da
área queimada acumulada. Deslocamentos e direções são descritores geométricos.

### Conferência de fórmulas e unidades (D-009/D-010)

Os indicadores de posição e forma das seções das pp. 58–63 incluem distância
e azimute dos cinco descritores, avanços, extensões, alterações e razões de
forma. O artigo usa o furacão Beryl como exemplo de aplicação. No BurnGeoFlow,
a observação é a área queimada acumulada e D-008 preserva a geometria
científica, inclusive na comparação com o método publicado.
[Oliveira e Barbosa, 2025](https://periodicos.utfpr.edu.br/rbgeo/article/view/19241).

| Indicador | Implementação e ponto de conferência |
| --- | --- |
| Distância e azimute entre extremos ou centroides | Inverso geodésico WGS84; km e graus a partir do norte, no sentido horário. A distância em km dividida por dias decorridos é a taxa de deslocamento do descritor. O azimute sem deslocamento é indefinido. |
| Avanço e extensão em eixos | A rotina exporta as diferenças de extremos da geometria integral no plano LAEA (km) e, separadamente, diferenças projetadas dos vértices de WGS84 escolhidos pelas trajetórias. Uma diferença de sinal entre as convenções de sul/oeste altera a forma da equação de extensão: com avanços orientados para fora, a variação da amplitude é a soma dos dois avanços. |
| Área, escala, mudança de forma e assimetria | Diferença de área em km² e diferença de índice de forma calculadas no comparador. Na versão indicadores-retro-3, as razões de área e forma são atual/anterior; os relativos dos extremos dividem deslocamentos com sinal pela extensão absoluta do eixo. Extensão exatamente nula implica razão indefinida. A homologação científica da seleção dos indicadores permanece pendente. |
| IGT, ganho e perda | Diferenças R1 ∖ R0 e R0 ∖ R1 em LAEA, com m² convertidos em km². A coluna legada `area_nova_km2` significa expansão geométrica bruta. A área recém-observada no P2 é uma medida distinta em D-005, calculada em relação à união de P1 anterior. |
| Direção IGT de ganho e de perda | O vetor de ganho parte do centroide anterior em direção ao centroide da parte acrescida. A rotina de perdas usa o sentido inverso, da parte perdida para o centroide anterior. A concentração de ganho é o módulo do vetor resultante ponderado por área, dividido pela área bruta do ganho, e é adimensional. A ausência de ganho deixa a concentração indefinida. |

As tolerâncias operacionais de coincidência de pontos e a concentração mínima
de 1% para exibir um azimute de ganho no legado precisam de justificativa e
análise de sensibilidade antes da adoção em v2. A referência de IGT tem autoria
distinta da publicação de TR de 2025. Os anais identificam a publicação de 2022
nas pp. 299–304. A [confrontação da Seção 2 e Figura 3](CONFRONTO_IGT_E_BIC.md) documenta a ambiguidade textual, as convenções e os testes de direção.
[Barbosa e Raquel A. A. C. Oliveira, 2022](https://urlib.net/ibi/8JMKD3MGPDW34P/487MBQ5).

### Segmentação temporal de referência (D-012)

Usar área total acumulada de P1 e dias decorridos desde o primeiro registro.
Antes de operacionalizar, especificar os modelos candidatos e verificar se
usam as mesmas observações, escala e definição de verossimilhança. Incluir
um modelo sem mudanças para cada família comparada. Comparar pelo menor
BIC, `k ln(n) − 2 ln(L̂)`, reportando `n`, `k`, log-verossimilhança máxima,
datas de quebra e restrições por candidato.
[Schwarz, 1978](https://doi.org/10.1214/aos/1176344136).

Para uma primeira comparação de candidatos gaussianos independentes com
variância comum desconhecida e SSE positivo, `σ̂² = SSE/n` e
`−2 ln(L̂) = n[ln(2π) + 1 + ln(SSE/n)]`. Com `m` pontos de mudança estimados,
uma contagem candidata é `k = 3m + 3` para interceptos independentes e
`k = 2m + 3` para linhas contínuas, incluindo o parâmetro de variância.
No caso de quebras escolhidas antes do ajuste, reavaliar sua contribuição a
`k`. Um piso numérico de SSE pode favorecer artificialmente modelos que
saturam a amostra. Se houver SSE zero, registrar a degeneração e revisar a
especificação da variância antes de usar o BIC gaussiano.
[Fearnhead, Maidstone e Letchford, 2019](https://doi.org/10.1080/10618600.2018.1512868).

- **Linhas por partes com interceptos independentes:** permite saltos na
  referência; verificar se representam a resolução temporal do produto ou
  artefatos. Contabilizar dois coeficientes por trecho, quebras estimadas e
  parâmetros do erro.
- **Linhas contínuas com mudanças de inclinação:** evita saltos na curva
  acumulada; contabilizar intercepto e inclinação iniciais, mudanças de
  inclinação, quebras estimadas e parâmetros do erro.
- **Modelos de erro:** a verossimilhança gaussiana independente é uma
  referência inicial para comparação exploratória; investigar autocorrelação
  dos resíduos da série acumulada. Se comparado um modelo de dependência
  que lide com intervalos irregulares, justificar a parametrização,
  contabilizar seus parâmetros e reportar os diagnósticos.
- **Admissibilidade:** fixar e justificar o número de observações e a
  duração mínima dos segmentos, os pontos de quebra elegíveis e o
  tratamento de variância residual nula antes de rodar a seleção. A rotina
  legada usa pisos e limites operacionais que ainda exigem revisão para v2.

Alinhar os indicadores a essas fases somente depois de estimá-las usando
P1. Definir como registrar intervalos de P2 que cruzem uma transição entre
fases. Reportar sensibilidade à família, autocorrelação e restrições.
Quando o BIC preferir o modelo sem mudanças, preservar esse resultado.
A validação E5 usa incêndios independentes selecionados por protocolo.

A comparação exploratória implementada e os resultados dos oito IDs estão em
[AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md).
A rotina independente não altera o segmentador legado nem a saída do Atlas;
restrições e hipótese de independência ainda não aprovadas.

### Evidência de implementação em indicadores-retro-3 (20/12/2026)

O [confronto matemático offline](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md)
reconstrói as posições e diferenças espaciais do P2 e verifica as fórmulas
documentadas por álgebra independente: 141.457 verificações de campos,
oito IDs, nenhuma divergência no comparador. O script pode ser repetido
para qualquer publicação v3. Não autoriza os parâmetros operacionais, não
substitui a leitura integral da fonte original IGT, a avaliação E4 nem E5.

### Execução de E4 em 20/12/2026

A [avaliação por evento](AVALIACAO_TR_IGT_E4.md) quantifica cobertura,
discordância circular, perturbação dos pesos, dependência dos cortes
e reconstrução em blocos temporais. Os controles e resultados adversos
integram a análise. Não fixam critérios para a etapa confirmatória.
