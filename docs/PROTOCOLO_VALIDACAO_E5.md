# Protocolo proposto para validação em novos eventos

Rascunho para a [issue #48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48).
A execução começa após estabilização E2, regressão E3 e avaliação exploratória
E4. Revisar e aprovar a especificação quantitativa antes de selecionar e
processar a amostra confirmatória. [Roteiro](ROTEIRO.md) · [D-010 a D-016](METODOLOGIA.md#d-010--avaliação-exploratória-da-aplicabilidade-dos-indicadores-trigt)

## Situação em 21/12/2026

[Primeira rodada do piloto](RESULTADOS_PILOTO.md) concluída com 4 dos 12 candidatos. O [manifesto de seleção](candidatos_e5.json) continua imutável. A revisão dos resultados manteve critérios, estratos e ordem das próximas rodadas. A análise tem caráter exploratório e preserva no denominador os casos curtos e as ausências de direção. A decisão sobre o protocolo confirmatório permanece separada do piloto.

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

Permanecem para aprovação após E4 o tamanho da amostra, os estratos e
limites de custo, os procedimentos quantitativos e os critérios de
aceitação. O congelamento e o relatório de resultados seguem pendentes.

### Atualização em 20/12/2026

O [piloto operacional](CATALOGO_E_PILOTO.md) já tem universo verificado,
12 candidatos, três rodadas e limites de execução. Os candidatos foram
definidos só com metadados. O estudo confirmatório e o processamento
dos novos eventos continuam pendentes.
