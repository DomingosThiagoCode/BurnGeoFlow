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
