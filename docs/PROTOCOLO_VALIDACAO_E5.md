# Protocolo proposto para validação em novos eventos

Rascunho para a [issue #48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48).
A execução começa após estabilização E2, regressão E3 e avaliação exploratória
E4. Revisar e aprovar a especificação quantitativa antes de selecionar e
processar a amostra confirmatória. [Roteiro](ROTEIRO.md) · [D-010 a D-016](METODOLOGIA.md#d-010--avaliação-exploratória-da-aplicabilidade-dos-indicadores-trigt)

## Situação em 21/12/2026

[Três rodadas do piloto](RESULTADOS_PILOTO.md) concluídas com os 12 candidatos do [manifesto original](candidatos_e5.json). O desenho dos estratos foi preservado. Os resultados do piloto são exploratórios. As regras abaixo são uma proposta para avaliar uma pergunta específica em dados ainda não examinados.

## Proposta de confirmação interna para séries longas

**Pergunta primária.** Ao reconstruir a concentração das direções de ganho, adicionar a taxa de deslocamento do centroide e a mudança do índice de forma reduz o erro absoluto médio em relação aos indicadores de P1 mais a representatividade do P2?

**Universo.** Usar o mesmo catálogo do Pantanal de 2020. Excluir os oito IDs de desenvolvimento e todos os 12 do piloto, inclusive os casos sem pares. Restam 2.448 IDs. O protocolo por blocos exige no mínimo 24 concentrações definidas, portanto no mínimo 25 posições. Há 16 eventos restantes com 25 ou mais datas no recorte, dez entre 25 e 30 e seis com 31 ou mais. A proposta abrange os 16, sem seleção de acordo com as respostas. Eles têm 5.556 registros no recorte. Múltiplos registros podem referir-se à mesma data. A duração no recorte não garante 24 concentrações válidas no P2. O alvo é esse subconjunto do catálogo, sem extrapolação para incêndios curtos ou outros anos. Essa escolha privilegia a comparação por blocos em relação a uma segunda amostra equilibrada de durações. A cobertura espacial e os casos curtos já foram descritos no piloto.

**Inclusão, falhas e custos.** Dividir em quatro lotes fixos de até quatro casos. Congelar candidatos, código e regra antes de consultar resultados dos novos eventos. Uma falha operacional suspende a aquisição, preserva o estado e exige revisão antes de retomar. Não substituir ou reordenar IDs. Manter os 16 no denominador da cobertura e reportar em separado ausências por falha, falta de ancestral ou ganho vazio. Uma concentração definida pode ter direção média indefinida. O critério do teste é a disponibilidade da concentração. Para as descrições espaciais registrar área final, forma final, máximo de componentes, convergências, duração efetiva, reparos e menor representatividade. Esses atributos são descritivos e não reclassificam a amostra.

**Cálculo fixado na proposta.** Repetir o [procedimento de E4](AVALIACAO_TR_IGT_E4.md) sem ajustar a penalidade ou escolher regressores segundo o resultado. Usar regressão ridge com penalidade unitária, sem penalizar o intercepto, padronização apenas no treino e quatro blocos cronológicos. Avaliar os dois últimos com o histórico anterior e excluir a última observação de treino a cada divisão. Os preditores e a concentração referem-se ao mesmo intervalo. P2 depende do último dia. A pergunta é de reconstrução contemporânea e não de previsão.

**Desfecho.** Para cada ID elegível calcular EAM ampliado menos EAM de P1 com representatividade. O EAM é a média dos resíduos absolutos das observações de teste do ID. O efeito primário é a mediana dessas diferenças, com um voto por incêndio. Valores negativos indicam menor erro. A mediana reduz a influência desproporcional de um único caso observada no piloto. Mostrar os resultados individuais, a média, o número de melhoras, empates e pioras e a faixa das medianas ao retirar um ID por vez. A faixa é um diagnóstico de influência, sem interpretação de intervalo de confiança. Comparações com P1 isolado e média de treino são secundárias e não substituem a referência primária.

**Interpretação.** Registrar vantagem descritiva consistente somente se a mediana for negativa e continuar negativa em todas as exclusões individuais. Aplicar a regra simétrica para piora. Se faltar comparação após uma exclusão, houver empate da mediana ou o sinal variar, classificar o resultado como inconclusivo. Mostrar a cobertura, incluindo não elegíveis. Não emitir conclusão definitiva com lotes pendentes ou falhas sem investigação. O critério é de direção e estabilidade do efeito, sem limiar arbitrário de importância física ou inferência populacional. Datas, concentração, área incorporada, expansão, diferenças angulares e cenários BIC continuam auxiliares. Toda alteração após observar respostas exige uma nova versão e outros casos.

## Seleção e congelamento

1. Registrar universo de seleção com versão GlobFire, coleções, regiões,
   período, data da consulta e filtros do catálogo. Deduplicar por
   identidade do evento e verificar vínculos quando a busca cruzar anos.
2. Reservar 24340828 e 24194371 para desenvolvimento, junto com qualquer
   outro evento utilizado para diagnóstico ou escolha de parâmetros.
   Registrar os IDs excluídos por esse motivo antes do sorteio.
3. Incluir candidatos com ID verificável e registros GlobFire rastreáveis
   dentro do universo definido. Registrar motivos de exclusão por candidato.
   Descrever dimensões, duração, forma, fragmentação e frequência de fusões
   usando fontes ou descritores P1 definidos previamente. Para características
   ausentes no catálogo, registrar a etapa em que serão medidas. Manter no
   inventário os candidatos com descritores ausentes e explicitar como
   participam da seleção. Preservar eventos de representatividade P2 baixa.
4. Congelar amostra inicial pequena, regra de ampliação, tamanho e composição,
   critérios e ordenação por estrato, semente se aplicável, regras de
   substituição e limites operacionais. Registrar lacunas de cobertura.
   Incluir manifesto com SHA de código, versões metodológica e de esquema,
   parâmetros e dependências. Separar o congelamento do acesso aos resultados
   TR/IGT confirmatórios. Uma alteração metodológica após análise dos
   resultados exige nova versão e uma amostra confirmatória independente.

## Execução e evidências

Para cada evento, registrar coleção e ano, ID, insumos e SHA-256,
contagens e datas efetivamente observadas em P1 e P2, representatividade,
estado de cada etapa, reparos, invariantes geométricos, logs, hashes de
saída, tempo, pico de memória e custo de aquisição. Usar a referência P1
para segmentação e aplicar os procedimentos congelados em E4 para
interpretabilidade, redundância, sensibilidade, robustez e diferenciação.
Registrar separadamente área nova e incorporação, e aplicar os controles
de escala, duração e representatividade definidos em E4.

Registrar ausências por etapa e causa, incluindo falha de aquisição,
bloqueio topológico, ausência de ancestral, denominador inválido e
indicador inaplicável. Manter os casos selecionados no denominador de
cobertura, com os motivos de execução incompleta. Calcular cada medida
com o denominador e as condições de aplicabilidade previstos no protocolo.
Ampliar conforme os limites e critérios congelados, com custos e falhas
acumulados registrados por rodada.

## Relatório

Publicar universo, fluxo de seleção, proporção de eventos processados,
resultados por estrato, condições de aplicabilidade e resultados negativos.
Identificar onde os dados sustentam aplicação parcial ou inaplicabilidade
de um indicador, com incerteza e limites de reprodutibilidade. Esta fase
avalia aplicabilidade interna ao GlobFire. Aferição com outros sensores
e alegações sobre propagação física requerem estudo separado.

A confirmação depende de decisão anterior à aquisição sobre o escopo e as regras propostas e de execução em casos distintos. O piloto não será reclassificado retrospectivamente.

### Registro histórico de 20/12/2026

O [piloto operacional](CATALOGO_E_PILOTO.md) já tem universo verificado,
12 candidatos, três rodadas e limites de execução. Os candidatos foram
definidos só com metadados. Naquela data o estudo confirmatório e o processamento
dos novos eventos ainda estavam pendentes.
