# O que movimento e forma acrescentam à análise de incêndios no Pantanal

**Confirmação interna no GlobFire v2 · Pantanal, 2020 · 21/12/2026**

O deslocamento do centroide e a variação da forma ajudaram a reconstruir a concentração das direções de ganho em **10 dos 11 incêndios comparáveis**, quando acrescentados aos indicadores do evento completo e à representatividade da região móvel. A diferença mediana de erro foi −0,03054 e permaneceu negativa ao retirar qualquer incêndio. Frente à média do histórico de cada caso, o modelo ampliado venceu em apenas 6 dos 11, com erro médio praticamente idêntico. Os resultados sustentam **aplicabilidade parcial**. Não justificam o uso universal do modelo ampliado.

[Protocolo anterior à aquisição](PROTOCOLO_VALIDACAO_E5.md) · [Amostra registrada](amostra_confirmacao_e5.json) · [Tabela por evento](confirmacao/eventos_e5.csv) · [Reprodução](#reprodução)

![Diferença de erro por incêndio. A inclusão de movimento e forma reduziu o erro em dez casos frente à referência principal e em seis frente à média de treino.](confirmacao/comparacao_e5.svg)

## Desenho e alcance

A pergunta foi se a geometria de uma linhagem específica acrescenta informação à descrição do incêndio inteiro. O **P1** agrupa todos os componentes acumulados conectados por borda ou vértice. O **P2** parte do maior componente final e segue um ancestral por vez, retrospectivamente, por interseção de área positiva. A cobertura temporal pode ser menor que a do evento. A representatividade é a porcentagem da área de P1 pertencente a P2.

Para cada intervalo de P2, o incremento geométrico é a superfície presente na segunda posição e ausente na primeira. A concentração direcional mede quanto as direções até os centroides das partes do ganho se alinham. Corresponde ao módulo da média dos vetores unitários ponderados por área. Aproxima-se de um quando há alinhamento e de zero quando as direções se compensam. Uma direção média pode ser indefinida. Sem ganho, não imputamos concentração zero.

Dos 2.468 IDs do catálogo, separamos os [oito casos de desenvolvimento](AVALIACAO_TR_IGT_E4.md) e os [12 do piloto](RESULTADOS_PILOTO.md). Dos 2.448 restantes, 2.432 tinham menos de 25 datas no recorte. Entraram **todos os 16** com pelo menos 25 datas. O [PR #76](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/76) registrou a regra antes da [lista do PR #77](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/77). Não houve substituições. O piloto orientou o desenho e ficou fora da estimativa.

A triagem considera o recorte do Pantanal. O processamento usa a coleção anual de cada ID completo. Por isso, 5.556 registros e 501 datas somadas no recorte correspondem a 6.998 registros e 532 datas somadas na extração integral. Seis eventos têm mais datas na série integral. Os estratos continuam definidos pelo recorte. As áreas podem incluir parcelas fora do bioma.

## Comparação pré-especificada

A unidade é o incêndio. Seguimos [o cálculo de E4](AVALIACAO_TR_IGT_E4.md) com pelo menos 24 concentrações definidas, quatro blocos cronológicos e teste nos dois últimos. Para cada bloco de teste, retiramos a última observação do treino anterior para evitar um extremo compartilhado. Usamos regressão ridge com penalidade 1, intercepto livre e padronização no treino. Os modelos usam as mesmas observações válidas dentro de cada incêndio.

- **P1** usa logaritmo de um mais a área anterior, a taxa de ganho e a contagem de componentes, além da dominância do maior componente e da duração do intervalo em dias.
- **Referência primária** acrescenta a representatividade do P2 aos preditores de P1.
- **Ampliado** acrescenta à referência o logaritmo de um mais o deslocamento diário do centroide em km/dia e a mudança no índice de forma.
- **Média de treino** usa a concentração média das observações disponíveis no treino daquele bloco.

O erro absoluto médio (EAM) de cada incêndio reúne seus dois blocos de teste. Cada incêndio tem peso igual na comparação. A diferença é o EAM ampliado menos o EAM da referência. É adimensional e não constitui uma porcentagem. A comparação usa informações do próprio intervalo e a seleção de P2 depende do último dia. Mede reconstrução contemporânea, sem testar previsão ou propagação física.

| ID | Concentrações | Teste | Média de treino | P1 | Referência | Ampliado | Diferença primária |
|---|---:|---:|---:|---:|---:|---:|---:|
| 24194735 | 25 | 12 | 0,08929 | 0,06808 | 0,06772 | 0,05183 | −0,01589 |
| 24194348 | 39 | 19 | 0,18802 | 0,21124 | 0,21126 | 0,20848 | −0,00278 |
| 23872356 | 24 | 12 | 0,19610 | 0,23757 | 0,23844 | 0,19022 | −0,04822 |
| 24477538 | 35 | 17 | 0,19640 | 0,19494 | 0,19492 | 0,16763 | −0,02729 |
| 24194973 | 32 | 16 | 0,26175 | 0,22973 | 0,22962 | 0,26811 | +0,03848 |
| 23872348 | 48 | 24 | 0,13011 | 0,14231 | 0,14250 | 0,14002 | −0,00248 |
| 23662682 | 26 | 12 | 0,32647 | 0,31336 | 0,31291 | 0,21468 | −0,09823 |
| 24340779 | 27 | 13 | 0,15160 | 0,16827 | 0,16831 | 0,13164 | −0,03668 |
| 24478420 | 26 | 12 | 0,15918 | 0,31932 | 0,31921 | 0,28867 | −0,03054 |
| 24340873 | 27 | 13 | 0,19827 | 0,30019 | 0,30040 | 0,25567 | −0,04473 |
| 24194399 | 33 | 16 | 0,20585 | 0,32851 | 0,32906 | 0,18634 | −0,14271 |

As diferenças usam os valores sem arredondamento. Há 166 observações de teste em 11 séries. A tabela seguinte agrega por evento. A última coluna mostra o intervalo das 11 medianas calculadas após retirar um caso por vez. É um diagnóstico de influência, sem interpretação de intervalo de confiança.

| Comparação do ampliado com | Menor / igual / maior erro | Diferença média | Mediana | Medianas após exclusão individual |
|---|---:|---:|---:|---:|
| P1 e representatividade, primária | 10 / 0 / 1 | −0,03737 | −0,03054 | −0,03361 a −0,02891 |
| P1 isolado | 10 / 0 / 1 | −0,03730 | −0,03065 | −0,03364 a −0,02898 |
| Média de treino | 6 / 0 / 5 | +0,00002 | −0,00589 | −0,01269 a +0,00023 |

A comparação primária atende à regra de **vantagem descritiva consistente**. No 24194399 a melhora foi a maior, −0,14271. No 24194973, o único caso com piora, o erro subiu de 0,22962 para 0,26811. Nesse caso a média de treino também superou o ampliado. No 23872348 e no 24194348, a redução frente à referência foi inferior a 0,003. O critério registrado avalia o sinal e a estabilidade, sem fixar uma diferença mínima de importância prática.

A média dos EAMs foi 0,22858 para a referência, 0,19121 para o ampliado e 0,19119 para a média de treino. O 24478420 ilustra o limite da comparação primária. A redução de 0,03054 frente à referência coexistiu com um erro 0,12949 maior que o da média de treino. A capacidade extra de reconstrução depende da referência escolhida. Como as duas variáveis entram juntas, o teste não separa a contribuição de cada uma.

## Cobertura e ausências

| Datas no recorte | Conferidos | Comparáveis | Melhoras | Diferença mediana | P1 / P2 | Verificações |
|---|---:|---:|---:|---:|---:|---:|
| 25–30 | 10 | 6 | 5 | −0,02628 | 293 / 284 | 61.276 |
| 31 ou mais | 6 | 5 | 5 | −0,03054 | 239 / 208 | 42.297 |
| Total | 16 | 11 | 10 | −0,03054 | 532 / 492 | 103.573 |

Dos 516 intervalos de P1, 40 ficaram sem um par de posições da linhagem P2. Dos 476 restantes, 22 não tiveram ganho. Nos demais 454 foi possível comparar direções e calcular concentrações. Os cinco eventos abaixo continuam nos resultados espaciais. A duração do evento inteiro por si só não garante cobertura da linhagem.

| ID | Datas P1 | Posições P2 | Intervalos sem par P2 | Pares sem ganho | Concentrações |
|---|---:|---:|---:|---:|---:|
| 24478532 | 25 | 25 | 0 | 1 | 23 |
| 23767802 | 26 | 25 | 1 | 2 | 22 |
| 24194892 | 28 | 23 | 5 | 0 | 22 |
| 24194679 | 44 | 24 | 20 | 1 | 22 |
| 24194761 | 25 | 25 | 0 | 1 | 23 |

O 24194679 foi o maior evento em área final, com 1.106,78 km², e teve 58 convergências. A menor representatividade de P2 foi 0,146%. Essa linhagem só cobre 24 das 44 datas. O exemplo mostra por que a seleção de P2 não deve substituir a descrição global do incêndio. O filtro de aplicabilidade pode favorecer linhagens persistentes e com ganho frequente.

## Interpretação geométrica e robustez

**Escala e fusões.** Nos 16 casos, a área final de P1 variou de 35,52 a 1.106,78 km². O máximo de componentes simultâneos variou de 3 a 38 e o índice de forma final de P2, de 4,30 a 10,03. Foram 2.861 componentes somados por data, 369 convergências, nenhuma divisão e nenhum desaparecimento no grafo. Dos 454 intervalos comparáveis, 252 coincidiram com alguma convergência de P1. Essa coincidência não identifica qual componente se fundiu com P2.

**Balanço da área.** Nos 476 pares, a soma dos ganhos de P2 incluiu 4.673,28 km² de área nova no evento e 1.400,16 km² já queimados que passaram a integrar P2. São somas por transição e por ID, sem dissolver sobreposições entre eventos. Não representam a área queimada total no Pantanal. O maior resíduo de partição D-005 reportado foi inferior a 0,000045 m².

**Direções.** O ângulo entre o deslocamento do centroide e a direção até o centroide do ganho total diferiu em até 0,00291°. A [relação geométrica entre ambos](AVALIACAO_TR_IGT_E4.md) explica a redundância observada. Já a diferença para a direção média das partes, ponderada por área, alcançou 66,28° no 24194399 em 04/08/2020, sem convergência de P1 naquele intervalo. A mediana das medianas por incêndio foi 1,61°. A direção média das partes e o deslocamento do centroide respondem a perguntas diferentes.

**Sensibilidade.** Dar o mesmo peso a cada parte alterou a direção média em até 176,99°. Excluir partes menores que 0,1% e 1% do ganho no ensaio alterou até 0,071° e 22,20°, respectivamente. Limiares de concentração de 1%, 5%, 10%, 25% e 50% preservariam 454, 454, 453, 434 e 370 intervalos. Mantivemos a regra registrada, sem escolher cortes a partir dos resultados.

**Reparos.** Houve 147 coleções ajustadas na origem, nenhuma feição excluída por falta de área e 132 reparos após a projeção em dez incêndios. A [tabela](confirmacao/eventos_e5.csv) inclui as contagens e os descritores individuais. Como diagnóstico posterior, só três casos comparáveis não tiveram reparos após a projeção. Neles a mediana foi −0,02729. Isso não mede o efeito causal de um reparo. Os resumos não permitem localizar cada alteração nem estabelecer tolerâncias universais.

**Segmentação.** A grade de BIC produziu 192 cenários e 29.268 ajustes candidatos, incluindo repetições entre cenários. Onze eventos tiveram datas de quebra sensíveis às escolhas do modelo e cinco tiveram cobertura insuficiente para a grade completa. Não há suporte para fixar fases oficiais.

## Execução e rastreabilidade

| Lote | Conferidos | Comparáveis | Páginas | Verificações | Segundos das tentativas concluídas |
|---|---:|---:|---:|---:|---:|
| 1 | 4 | 2 | 25 | 22.989 | 665,17 |
| 2 | 4 | 4 | 44 | 30.425 | 1.590,98 |
| 3 | 4 | 3 | 48 | 24.959 | 592,61 |
| 4 | 4 | 2 | 59 | 25.200 | 759,41 |

As 16 aquisições usaram lote e entregaram 8.377 feições P1 em 176 páginas. As tentativas concluídas somaram 3.608,17 s. Duas interrupções de escrita no 23767802 acrescentaram 224,55 s, totalizando 3.832,72 s de processamento medido. O pico de memória residente amostrado foi 119,63 MiB. O tempo exclui esperas entre comandos e não mede custo monetário nem consumo de processamento no servidor.

A [retomada da #78](RETOMADA_E5_LOCAL.md) preservou os dois primeiros resultados e o P1 do terceiro. Os indicadores do terceiro foram refeitos localmente. Nenhum caso ficou interrompido. O relatório registra **103.573 verificações de campos e zero divergências** na origem. Essa contagem mede controles de integridade e de fórmulas, sem aumentar o tamanho da amostra estatística.

## Reprodução

A [revisão verificada](https://github.com/DomingosThiagoCode/BurnGeoFlow/tree/93f958bdc93e50250622ee8cfc27c67190ec93f4) preserva a amostra e o protocolo. A origem registrou Python 3.12.0, Shapely 2.2.0, GEOS 3.14.1, pyproj 3.8.0 e PROJ 9.8.1. O manifesto foi gravado às 16h26 UTC de 21/12/2026 antes das aquisições e coincide com o arquivo incorporado ao relatório. O último registro foi às 21h05 UTC.

| Objeto | SHA-256 do JSON canônico |
|---|---|
| Seleção | `ed0270fe82bf16f62dc11a4ec9afcad752957ed184b30d66608d5381a140a904` |
| Manifesto | `6f9e8f51acf625ed740903c5a25d2dac31b600e90883dcfe3d108433d0a696eb` |
| Relatório sem o próprio campo de hash | `8374d85d3e8b9cf4c4ed7bef018bd112c51492e1944ca8babce4ea0c6cff82d7` |

O verificador confrontou a lista, a ordem, os hashes registrados de 28 arquivos do piloto e seis arquivos adicionais, os períodos, as contagens, os tamanhos dos blocos e a síntese. As assinaturas registradas dos brutos e de P1 reproduzidos coincidiram com as originais nos 16 IDs. Os hashes verificam integridade, sem autenticar o remetente ou incluir toda dependência indireta. Para reprodução integral, preserve também a revisão do Git e os insumos de origem.

Com o ambiente de patches ativo e os dois arquivos da execução, use uma pasta de saída nova.

```sh
python -m scripts.confirmar_e5 --conferir confirmacao.json
python -m scripts.relatorio_e5 confirmacao.json manifesto.json --saida resultado-e5
```

A [tabela pública](confirmacao/eventos_e5.csv) permite refazer as diferenças, as medianas e as exclusões individuais sem acessar contas ou arquivos pessoais. Células vazias em teste e EAM indicam inaplicabilidade. Para verificar os agregados públicos e a figura, execute `python -m unittest discover -s tests -p "test_relatorio_e5.py"`. As geometrias, os ZIPs e os resíduos individuais dos modelos ficaram na máquina de origem. Esta revisão recalculou as comparações a partir dos EAMs por incêndio. Repetir interseções e regressões exige os dados originais.

## Decisão de uso

Manter P1 como contexto e interpretar P2 com sua cobertura, representatividade, área nova e incorporação. Mostrar a direção junto com a concentração. Usar deslocamento diário e variação de forma como descritores complementares nas séries elegíveis. Em comparações futuras, preservar a média de treino como referência simples. A concentração não deve ser substituída automaticamente pelo modelo.

O teste encerra a pergunta interna delimitada na [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48). A mesma fonte gera preditores e resposta. A análise de um ano e bioma não elimina dependência espacial ou temporal entre eventos. A extensão a séries curtas, outros anos e sensores exige outro protocolo com casos inéditos. Para estudar propagação física, seria preciso confrontar as geometrias com observações independentes de frente do fogo, compatibilizando datas e resolução espacial.
