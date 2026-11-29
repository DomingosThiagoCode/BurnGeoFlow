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

### Segmentação temporal de referência (D-012)

Usar área total acumulada de P1 e dias decorridos desde o primeiro registro.
Antes de operacionalizar, especificar os modelos candidatos e verificar se
usam as mesmas observações, escala e definição de verossimilhança. Incluir
um modelo sem mudanças para cada família comparada. Comparar pelo menor
BIC, `k ln(n) − 2 ln(L̂)`, reportando `n`, `k`, log-verossimilhança máxima,
datas de quebra e restrições por candidato.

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
