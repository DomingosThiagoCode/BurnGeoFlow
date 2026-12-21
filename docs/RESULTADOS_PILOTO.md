# Piloto do Pantanal em 2020

## Rodada 1 · 21/12/2026

**Quatro dos quatro eventos da rodada foram conferidos. Oito dos 12 candidatos aguardam as próximas rodadas.** O catálogo autenticado atendeu à [#31](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/31). O piloto contribui para a [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48). A aplicabilidade dos indicadores em uma amostra confirmatória independente continua em investigação.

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

O próximo passo é a rodada 2 do [mesmo plano](CATALOGO_E_PILOTO.md). Os quatro incêndios já observados integram o piloto e devem ficar fora de uma futura amostra confirmatória se forem usados para ajustar a metodologia.

### Conferência de relatórios recebidos

Na raiz do projeto atualizado, com o ambiente de patches ativo, use o comando abaixo. Para acumular rodadas, acrescente os caminhos dos relatórios 2 e 3 em ordem, conforme estiverem disponíveis.

```bash
python -m scripts.consolidar_piloto execucoes/homologacao_piloto/rodada-1.json
```

A ferramenta lê somente relatórios e arquivos de código locais. Mantém as ausências e as rodadas faltantes explícitas. Exige o mesmo código do piloto, permitindo diferenças entre LF e CRLF ao conferir a cópia de análise. Uma rodada parcial interrompe a sequência. A ferramenta não usa credenciais, não altera o controle de execução e não autentica a procedência de um arquivo recebido.
