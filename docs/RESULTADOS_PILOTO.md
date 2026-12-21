# Piloto do Pantanal em 2020

## Rodada 2 · 21/12/2026

**Oito dos 12 incêndios do piloto foram conferidos.** Na segunda rodada, os quatro eventos passaram pelas verificações aplicáveis na máquina de origem. O relatório registra 12.288 comparações de campos sem divergências, 62 observações P1 e 62 posições P2. Todos os 58 pares P2 permitiram comparar direções. A cobertura nas duas rodadas foi de 104 pares direcionais em 105 pares P2. Dois incêndios de data única entram na avaliação espacial e não geram pares.

### Comparação entre as duas rodadas

Os estratos usam as datas observadas na área de interesse antes do processamento. Os acumulados abaixo se referem **somente aos oito novos eventos**, separados dos oito casos de desenvolvimento. Um componente contado em duas datas contribui duas vezes para o total de componentes por data.

| Datas no estrato | Conferidos / planejados | Componentes por data, somados | Pares direcionais / pares P2 | Convergências P1 | Eventos com teste por blocos |
|---|---:|---:|---:|---:|---:|
| 1 | 2/3 | 2 | Inaplicável | 0 | 0 |
| 2–7 | 2/3 | 5 | 3/3 | 0 | 0 |
| 8–30 | 2/3 | 82 | 31/31 | 14 | 0 |
| 31 ou mais | 2/3 | 235 | 70/71 | 31 | 2 |
| **Total** | **8/12** | **324** | **104/105** | **45** | **2** |

Os dois incêndios mais longos concentram 70 das 104 comparações. Por isso apresentamos as diferenças angulares e os erros por evento. O desenho balanceado por duração não estima a frequência regional dos comportamentos. Os relatórios das duas rodadas registram 20.643 comparações de campos sem divergências. Usamos 24 páginas de aquisição e 113 posições em cada calendário.

### Eventos adquiridos na segunda rodada

| ID | Período em 2020 | Datas P1 e P2 | Área final P1 em km² | Máximo de componentes simultâneos | Mínimo de P2 sobre P1 | Verificações |
|---|---|---:|---:|---:|---:|---:|
| 24341960 | 17/08 | 1 | 0,21422 | 1 | 100% | 53 |
| 23872332 | 06–07/03 | 2 | 0,85543 | 1 | 100% | 192 |
| 24341273 | 18/08–10/09 | 21 | 164,96236 | 13 | 33,33% | 3.668 |
| 24477909 | 03/09–12/10 | 38 | 1.127,06972 | 19 | 63,16% | 8.375 |

Os dois primeiros IDs usaram aquisição interativa e os outros dois, lote. As 16 páginas representam 647 feições acumuladas antes do agrupamento, geradas a partir de 736 registros da fonte. P1 reuniu 233 componentes por data. O 24341273 tem três dias sem observação e o 24477909 tem dois. As lacunas não foram preenchidas.

O 24341273 teve três reparos após a projeção LAEA. O 24477909 teve nove coleções normalizadas na entrada. São etapas diferentes. Nenhum caso registra exclusão de feições por ausência de área ou empate na escolha do ancestral. O maior resíduo absoluto de fechamento foi de aproximadamente 0,00000227 m². O relatório recebido informa quantos reparos ocorreram. A localização e o efeito individual de cada um exigem os produtos geométricos da origem.

### Quando a direção do centroide e a média das partes divergem

| ID | Pares comparáveis | Mediana da diferença | Maior diferença e data final | Mediana da concentração |
|---|---:|---:|---|---:|
| 24341960 | 0 | Inaplicável | Inaplicável | Inaplicável |
| 23872332 | 1 | < 0,00001° | < 0,00001° em 07/03 | 1,000 |
| 24341273 | 20 | 2,35° | 13,19° em 25/08 | 0,877 |
| 24477909 | 37 | 2,17° | 75,72° em 09/09 | 0,836 |

Em 09/09 no 24477909, a direção do deslocamento do centroide e a direção até o centroide do ganho total diferiram em menos de 0,000001°. Ao comparar a primeira com a média circular das direções das partes ponderada por área, a diferença chegou a 75,72°. Esse intervalo não apresentou convergência em P1. Na rodada 1, a maior discordância ocorreu em um intervalo com convergência. A ocorrência de uma convergência é insuficiente para explicar o padrão nos dois casos. A [interpretação geométrica](#informação-geométrica-e-sensibilidade) discute o papel da distância e da ponderação.

Houve 29 convergências no grafo de P1 distribuídas em 28 intervalos direcionais. Uma convergência conta um componente com mais de um antecessor por área positiva. Vários componentes podem convergir entre as mesmas datas. Atribuir pesos iguais às partes mudou a direção do 24477909 em até 125,41°. No teste que exclui partes com menos de 1% da área de ganho, a mudança máxima nesse evento foi de 6,96°. Os produtos publicados mantiveram as partes originais.

### O ganho de informação depende do evento

Apenas dois dos oito casos atingiram o mínimo de 24 concentrações definidas do [teste exploratório por blocos](AVALIACAO_TR_IGT_E4.md). O modelo ampliado adiciona movimento do centroide e variação da forma ao modelo com P1 e representatividade do P2. A tabela mostra o erro absoluto médio ao reconstruir a concentração, em que valores menores indicam melhor ajuste nos blocos de teste.

| ID | Observações de teste | P1 | P1 e representatividade | Modelo ampliado | Mudança ao adicionar movimento e forma |
|---|---:|---:|---:|---:|---:|
| 23963872 | 16 | 0,3375 | 0,3353 | 0,2007 | −0,1346 |
| 24477909 | 18 | 0,1394 | 0,1393 | 0,1491 | +0,0098 |

A inclusão de movimento e forma reduziu o erro no primeiro evento e aumentou no segundo. O sinal também se inverte quando a referência é o modelo com P1 sozinho. Com dois eventos e variáveis contemporâneas, o teste não sustenta uma vantagem geral nem permite prever o comportamento futuro do fogo.

Em 48 cenários de BIC nesta rodada, três séries careceram de cobertura para a comparação completa. No 24477909, os cenários A e B indicaram 14/09 e 30/09 em todas as correlações testadas. O cenário C selecionou o modelo sem quebra. Nas duas rodadas, seis séries têm cobertura insuficiente e duas são sensíveis à especificação. Nenhuma divisão em fases foi adotada.

### Evidência e limites da revisão

A rodada durou 507,73 s entre o início e a última gravação. Na ordem da tabela de eventos, foram 17,33 s, 11,63 s, 191,91 s e 286,80 s por ID. O pico de memória RSS amostrado foi de 103,63 MiB. Esses tempos incluem o processamento e as conferências. Não representam cobrança do serviço.

Reproduzimos a seleção a partir do catálogo anual do Pantanal. Os quatro IDs, os limites de datas, as quantidades de observações e as contagens da fonte coincidiram com o recorte original. Conferimos o SHA-256 dos relatórios e a identidade dos 28 arquivos de código. Os hashes informados para brutos e P1 reproduzidos coincidiram com os originais nos quatro eventos. As verificações espaciais e dos ZIPs ocorreram no computador do operador. Nesta revisão foram examinados os relatórios, sem reaquisição ou acesso direto aos novos perímetros.

| Referência | SHA-256 |
|---|---|
| Relatório canônico da rodada 2 | `718b47e089cd787c200a464e4c1640871adfbc80b166e13c76fb0f2efbbbda2e` |
| Arquivo da rodada 2 em bytes | `c9331ba3f6fec72b65ac450f3c6bf19f8871be20ff52270648afd7830b4b013b` |

A [rodada 3](CATALOGO_E_PILOTO.md#continuação-do-piloto) mantém o plano original. Sua conclusão completa o piloto operacional. A avaliação confirmatória em amostra separada permanece uma etapa da [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48).


## Rodada 1 · 21/12/2026

**Quatro dos quatro eventos da rodada foram conferidos. Ao fim da primeira rodada, oito dos 12 candidatos aguardavam processamento.** O catálogo autenticado atendeu à [#31](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/31). O piloto contribui para a [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48). A aplicabilidade dos indicadores em uma amostra confirmatória independente continua em investigação.

### O que foi conferido

O operador executou a [versão da #73](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/34ce0f30671263338de3fa88313d3f1764e28452) de 11h42min13s a 11h51min19s UTC. O ambiente registrou Python 3.12.0, Shapely 2.2.0, GEOS 3.14.1, pyproj 3.8.0 e PROJ 9.8.1. O relatório local registra a releitura dos caches, a reprodução da aquisição a partir das páginas e as verificações de geometria, linhagens, álgebra e ZIP.

Esta revisão recebeu apenas o relatório. Conferimos seu SHA-256 canônico, as 28 referências de código considerando LF e CRLF e a coerência interna de IDs, assinaturas, calendários, cobertura e cenários. Reconstruímos o [manifesto original](candidatos_e5.json) a partir do catálogo do Pantanal de 20/12/2026. Nos quatro casos, a primeira e a última data, o número de observações e a contagem de registros da aquisição coincidiram com a seleção pela área de interesse. Essa correspondência precisa ser testada a cada rodada. Os ZIPs e as respostas individuais do GEE ficaram com o operador. A revisão do relatório não reproduz de forma independente as operações sobre esses arquivos.

| Referência | SHA-256 |
|---|---|
| Plano canônico | `9658a2eacfad5eefe32c5603b685087790e75c6bacd7d49b3430e815b6162e8c` |
| Relatório canônico, excluído o próprio campo de integridade | `bd3ad349071b254a55d610839d557c610402b20e2d32c49811dc27cf2229dfcb` |
| Arquivo recebido, bytes originais | `fa769154ef1c8cb56c44f9a3499c67688e0ca1ca893f201615c9d3a174dae961` |

### Catálogo autenticado

Consultas de metadados no dia **01/09/2020 UTC**. A área de teste é o polígono em WGS84 definido em [homologar_piloto.py](../scripts/homologar_piloto.py). Conferimos as três assinaturas de geometria, a quantidade de partes e o tamanho da maior parte usando os limites do IBGE e o desenho original. A resposta vazia tem a assinatura da lista vazia.

| Área | Partes | Maior GeoJSON em bytes | Registros | IDs distintos | Releitura offline registrada |
|---|---:|---:|---:|---:|---|
| Mato Grosso do Sul | 1 | 490.324 | 74 | 26 | Idêntica |
| Brasil | 14 | 1.852.785 | 4.323 | 1.837 | Idêntica |
| Desenho | 1 | 106 | 0 | 0 | Idêntica |

Os recortes brasileiros usaram deduplicação pelo índice na coleção. As três consultas se sobrepõem espacialmente. Não somar seus resultados. Os quatro incêndios abaixo vieram da seleção anual do Pantanal, separada desse teste de um dia.

### Aquisição e cobertura

Houve três aquisições interativas e uma em lote, a do 23963872. Em oito páginas foram recebidas 263 feições P1 acumuladas a partir de 286 registros da fonte. O agrupamento por data resultou em 91 componentes, com 51 observações P1 e 51 posições P2. O 24477569 teve quatro coleções normalizadas na entrada. O relatório não registra exclusões por falta de área, reparos após projeção nem empates de ancestralidade. Os hashes dos brutos e dos P1 normalizados coincidiram com os reproduzidos na origem.

| ID | Período | Datas P1 e P2 | Componentes por data, somados | Área final P1 em km² | Mínimo de P2 sobre P1 | Convergências em P1 | Campos conferidos |
|---|---|---:|---:|---:|---:|---:|---:|
| 23964116 | 03/04 | 1 | 1 | 0,64207 | 100% | 0 | 53 |
| 24477718 | 18–20/09 | 3 | 3 | 0,64172 | 100% | 0 | 331 |
| 24477569 | 07–19/09 | 12 | 26 | 67,38291 | 50,00% | 5 | 1.953 |
| 23963872 | 05/04–10/05 | 35 | 61 | 109,33670 | 33,33% | 11 | 6.018 |

**8.355 verificações de campos sem divergências** pelos critérios de comparação da [auditoria](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md). O maior resíduo absoluto de fechamento registrado foi 0,000283 m², no 24477569. Os dois eventos mais longos têm um dia sem observação cada. Não interpolamos esses dias. As convergências se referem ao grafo completo de P1. Cada uma exige contexto para ser atribuída à linhagem P2.

O intervalo entre a criação e a última gravação do relatório foi de 546,35 s. Inclui as consultas ao catálogo e as verificações, sem o tempo de instalação. As etapas por evento levaram 18,69 s, 16,28 s, 29,47 s e 170,48 s na ordem da tabela. O pico de RSS amostrado nessas etapas foi 144,53 MiB. A amostragem de 0,2 s pode omitir picos entre medições e não mede consumo do servidor.

### Informação geométrica e sensibilidade

A trajetória do centroide (TR) e a média circular das direções das partes de ganho ponderada por área (IGT) puderam ser comparadas em **46 dos 47 pares P2**. O 23964116 não tem par temporal. No 23963872 um intervalo não apresenta ganho. A ausência ficou fora da comparação direcional.

| ID | Pares comparáveis / pares P2 | Mediana da diferença angular | Máximo e data de término | Mediana da concentração |
|---|---:|---:|---|---:|
| 23964116 | 0/0 | Inaplicável | Inaplicável | Inaplicável |
| 24477718 | 2/2 | < 0,00001° | < 0,00001° em 20/09 | 1,000 |
| 24477569 | 11/11 | 2,08° | 21,31° em 12/09 | 0,951 |
| 23963872 | 33/34 | 1,53° | 63,38° em 04/05 | 0,649 |

No 23963872 em 04/05, o vetor do centroide anterior ao centroide do ganho total diferiu da TR em apenas 0,0000393°. Já a média das direções das partes diferiu em 63,38°. As operações respondem a perguntas distintas. No plano, quando o ganho é a única mudança, o deslocamento do centroide é proporcional ao vetor até o centroide do ganho. Nessa conta, uma parte distante contribui mais que outra de mesma área próxima ao centro. A média circular usa direções de comprimento unitário e pesos por área. Por isso a distância deixa de entrar como fator de peso. A diferença observada por si só não identifica propagação física ou causa de uma fusão.

Atribuir pesos iguais às partes alterou a direção em até 166,46° no 23963872. Excluir partes abaixo de 1% no cenário experimental alterou no máximo 0,00038° nessa rodada. O efeito foi muito maior em [dados de desenvolvimento](AVALIACAO_TR_IGT_E4.md). Não eliminamos partes nem ajustamos os limiares. Com cortes operacionais de 1%, 5%, 10%, 25% e 50% na concentração, restariam 46, 46, 45, 41 e 37 direções, respectivamente.

No 24477718 a concentração máxima gravada foi `1.0000000000000002`, o número de ponto flutuante imediatamente acima de 1. O consolidador preserva o relatório e emite um alerta de arredondamento. A apresentação arredondada é 1,000. A regra não altera áreas, topologia ou a escolha dos indicadores.

### Limites das conclusões

Apenas o 23963872 comportou o teste de [reconstrução por blocos temporais](AVALIACAO_TR_IGT_E4.md). Em 16 observações de teste, o erro absoluto médio da concentração foi 0,2675 usando a média de treino, 0,3375 com P1, 0,3353 com P1 e representatividade e 0,2007 incluindo movimento e forma. A melhora do último modelo em um único evento é exploratória. Os preditores são contemporâneos e o P2 depende da observação final.

Nos 48 cenários de BIC, três eventos tiveram cobertura insuficiente para testar a estabilidade. No 23963872, o cenário A com correlação diária zero indicou 18/04 e 28/04. O cenário C com a mesma correlação indicou 23/04 e, com correlação 0,9, nenhuma quebra. Não há suporte para uma divisão oficial em fases. Os cenários e a contagem de parâmetros estão no [confronto metodológico](CONFRONTO_IGT_E_BIC.md).

Os quatro incêndios já observados integram o piloto e devem ficar fora de uma futura amostra confirmatória se forem usados para ajustar a metodologia.

## Conferência de relatórios recebidos

Na raiz do projeto atualizado, com o ambiente de patches ativo, use o comando abaixo. Para incluir a terceira rodada, acrescente o caminho do terceiro relatório ao final. O resumo separa rodadas, estratos e eventos. Diferenças de erro negativas indicam menor erro do modelo ampliado.

```bash
python -m scripts.consolidar_piloto execucoes/homologacao_piloto/rodada-1.json execucoes/homologacao_piloto/rodada-2.json
```

A ferramenta lê somente relatórios e arquivos de código locais. Mantém as ausências e as rodadas faltantes explícitas. Exige o mesmo código do piloto, permitindo diferenças entre LF e CRLF ao conferir a cópia de análise. Uma rodada parcial interrompe a sequência. A ferramenta não usa credenciais, não altera o controle de execução e não autentica a procedência de um arquivo recebido.
