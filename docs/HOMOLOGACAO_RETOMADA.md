# Homologação da aquisição, linhagens e retomada em 20/12/2026

## O que foi efetivamente exercitado

O lote do operador continha oito aquisições GlobFire de 2020, quatro interativas e quatro batch com estado COMPLETED. A partir das 699 respostas paginadas preservadas, a rotina de produção refez os GeoJSONs brutos e a normalização de 34.748 feições, 284 datas somadas e 427 coleções geométricas ajustadas, sem feições descartadas por ausência de área. Conferimos a identidade do evento, coleção, estratégia, paginação, assinatura e SHA-256 contra o diagnóstico original. A reprodução local diferiu em bytes pela terminação CRLF do Windows. Normalizando **somente** a última quebra para LF, os oito brutos e os oito P1 reproduziram o conteúdo de origem. Os hashes integrais ficam em [evidências](evidencias_aquisicao.json).

São aquisições reais entregues pelo operador. A reprodução não acessou o GEE, nem certifica disponibilidade atual do serviço, quotas ou credenciais. A pesquisa geográfica do catálogo é independente (#31).

Em uma cópia das execuções, a partir da raiz do projeto, execute os comandos abaixo. Para reconstruir uma publicação, copie antes o diretório de aquisição para uma pasta de trabalho separada, preservando os originais. Use o diretório que contém o manifesto de cada publicação ao comparar. Em publicações anteriores sem v3, informe em `--referencia` o JSON v3 calculado sobre aquela publicação.

```bash
python -m scripts.conferir_aquisicao_gravada execucoes 24194371 24194951 24340828 24478568 24612885 24613294 24777162 24777166
python executar_pipeline.py --patches --id 24340828 --origem brutos --saida trabalho/24340828
python -m scripts.comparar_publicacoes_retro ORIGINAL REGERADO 24340828
python -m unittest discover -s tests -p "test_homologacao_retro.py" -v
```

## Recuperação

A leitura incremental descarta cada dicionário GeoJSON após conversão. As geometrias GEOS necessárias à projeção, vizinhança e às trajetórias permanecem na memória. Não há simplificação. Os checkpoints de análise ficam em `patches/.retomada/<chave>` durante a exportação e em `.retomada/<chave>` na publicação para cálculo direto. A chave inclui os hashes de P1, P2 e série, evento, versão, código e ambiente numérico. Os arquivos de resultados têm nome, chave e SHA conferidos na leitura. Uma divergência interrompe o uso. Preserve a pasta para diagnóstico e mova-a para fora da área de retomada antes de refazer um checkpoint danificado.

O estado registra etapa, segundos e RSS amostrado. Há contexto por intervalo e diagnóstico de exceção em `falha.json`. Uma terminação externa pode impedir a escrita do diagnóstico. A repetição com as mesmas entradas relê as geometrias e refaz a projeção, reutilizando trajetórias e intervalos íntegros. Se for necessário reiniciar a exportação desde os brutos, a reconstrução de P1/P2 também é refeita. A publicação dos indicadores é atômica. Em falha tratada, o ZIP de geometrias pode continuar disponível e o painel distingue os dados preliminares da análise completa.

No 24194371 encerramos deliberadamente o processo com SIGTERM após gravar oito intervalos. Não havia publicação de indicadores. Outro processo reutilizou os oito intervalos e as trajetórias, concluiu em 247,25 s adicionais e atingiu 407.468 KiB de RSS máximo. O JSON ordenado sem a assinatura dos insumos teve SHA-256 `5a4b775ca036434b936701c99c32e70b6d311505545ca44a36c344abb875637b`, idêntico ao do cálculo sem a otimização. O mesmo confronto sobre P1/P2 publicados foi exato nos outros sete eventos. Retirar a assinatura aqui serve apenas à comparação, nunca à validação do cache.

A falha de 10–11/09 do 24194371 está detalhada no [diagnóstico](DIAGNOSTICO_TOPOLOGIA_LINHAGENS.md). A repetição de aproximadamente 1,19 m² na soma das interseções exige medir a união. Não houve corte artificial, ajuste de tolerância ou retirada de feições. O [controle independente](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md) e a [auditoria dos indicadores](AUDITORIA_INDICADORES_2026-12-20.md) complementam esta verificação.

## Cadeia completa e consumo

Revisão #68, SHA de código `582ff456c65cc45a97432d7cbd7774aba89971fe`.
Em Linux com Python 3.12.16, Shapely 2.2.0, GEOS 3.14.1, pyproj
3.8.0 e PROJ 9.8.1. São observações individuais sob carga variável.
O pico de processo é `ru_maxrss` em KiB. A cadeia inclui CLI desde os
brutos copiados, testes de CRC e verificação de arquivos, inclusive
materialização em memória pelo programa de medição. Não se deve
atribuir esse pico apenas à análise. A comparação isolada usa
as mesmas publicações e cache inicialmente vazio.

| Evento | Indicadores antes, s / KiB | Indicadores depois, s / KiB | Cadeia, s / KiB |
|---|---:|---:|---:|
| 24194371 | 349,64 / 695.384 | 328,98 / 410.232 | 476,42 / 1.423.384 |
| 24340828 | 4,26 / 82.144 | 3,87 / 65.972 | 5,55 / 91.216 |

Redução do pico isolado de 41,0% e 19,7%, respectivamente. A entrada
bruta ainda é volumosa. Não há garantia de tempo ou memória em outra máquina.

Os oito ZIPs da CLI passaram no CRC. Comparação das publicações do operador
com a regeneração Linux desde os brutos reais, usando v3 sobre ambas.
A última coluna é o maior desvio absoluto de qualquer campo de área
após conversão para m². O comparador preserva as diferenças observadas.

| ID | Feições P1 agrupadas | Posições P2 | Vínculos | Máx. em m² |
|---|---:|---:|---:|---:|
| 24194371 | 7569 | 125 | 7535 | 1,200533e-4 |
| 24194951 | 560 | 35 | 553 | 5,371703e-6 |
| 24340828 | 314 | 57 | 313 | 5,059064e-6 |
| 24478568 | 328 | 38 | 324 | 4,774847e-6 |
| 24612885 | 41 | 8 | 40 | 1,548983e-6 |
| 24613294 | 92 | 16 | 90 | 5,655920e-6 |
| 24777162 | 1 | 1 | 0 | 2,775558e-11 |
| 24777166 | 1 | 1 | 0 | 2,307599e-7 |

As coordenadas e a ordenação de 8.906 feições de P1 e 281 de P2
coincidiram. Não houve diferença em datas, ranks, método de continuidade,
8.855 vínculos, 1.405 pontos, 1.365 segmentos, 273 linhas de indicadores
TR, 11.275 incrementos ou 2.705 reduções. O P2 termina no maior componente
em todos os casos. Nenhum empate integral. No 24194371 começa na quarta
observação, em 17/07. Cada ID de uma data preserva cinco descritores e
zero transições.

O maior desvio foi no total da série. Também mudaram proporções (até
3,50 × 10⁻¹¹ ponto percentual), densidade (até 5,05 × 10⁻¹² componente/km²)
e divisão (até 1,53 × 10⁻¹³). Não há identidade binária entre os produtos
reconstruídos em ambientes diferentes. Nenhum desses valores foi adotado
como tolerância de edição de geometria.
