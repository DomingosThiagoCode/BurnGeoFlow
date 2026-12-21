# BurnGeoFlow | Patches para QGIS

No Windows, extraia a pasta inteira e abra BAIXAR_PATCHES.cmd. Use Python 3.11 ou mais recente (preferência 3.12 x64). O atalho cria um ambiente isolado e instala as dependências. O primeiro uso requer internet. Não precisa de Node, PostgreSQL ou QGIS para baixar.

1. Informe o ID numérico GlobFire. Se já tem P1, cole o caminho do GeoJSON acumulado do BurnGeoFlow ou arraste o arquivo para a janela. Para buscar automaticamente, aperte Enter.
2. Sem arquivo local ou cache, informe o ano da coleção (2001–2020), ou Enter para buscar. Informe o ID do projeto Google Cloud habilitado para Earth Engine se EE_PROJECT_ID ainda não estiver configurado. Autorize a conta Google no navegador quando solicitado. Não cole tokens em arquivos. Para eventos grandes o modo lote do GEE precisa de permissão para criar assets temporários no projeto.
3. Aguarde a mensagem Arquivo pronto. O atalho copia o ZIP para Downloads dentro da pasta do programa. Digite outro ID ou Enter para sair. No QGIS extraia o ZIP e adicione os dois GeoJSONs como camadas vetoriais. Use data como instante temporal. O rank vale só dentro da data.

Linux e macOS com Python 3.11+ em ambiente virtual:

    python -m pip install -r requirements-patches.txt
    python baixar_patches.py

Na instalação completa, depois de recompilar o frontend com npm ci e npm run build, reinicie o servidor. Em Processamento, escolha a origem e clique em **Baixar patches** ou **Adicionar à fila**. O download aparece no histórico da tarefa. O processo web é não interativo. Antes de usar GEE nele, configure EE_PROJECT_ID no .env e autentique localmente com earthengine authenticate. O painel não inicia análises legadas.

CLI para uso em lote controlado, um ID por chamada:

    python executar_pipeline.py --id 12345 --ano 2020 --patches --origem auto
    python executar_pipeline.py --id 12345 --patches --p1 caminho/P1_componentes_12345.geojson

O ID 12345 é ilustrativo. A opção auto procura P1 primeiro no cache da exportação, depois nos dados da execução e nos dados do repositório. Consulta o GEE somente se faltar. O modo gee exporta exclusivamente P1 acumulado, tanto interativamente quanto em lote. O P2 retrospectivo é calculado apenas no Python, depois de agrupar os patches por contato. O modo brutos reutiliza somente P1 da pasta brutos_gee; não necessita P2 legado. O cache remoto novo fica em patches/aquisicao_p1; caches dos pares históricos permanecem intactos e podem fornecer o P1 já existente.

Os resultados ficam em execucoes/ID/patches/CHAVE. Cada exportação gera um diretório novo. P1 agrega contatos por vértice ou borda após separar multipartes. P2 é o maior final rastreado para trás por interseção positiva, com desempates D-004. Sem ancestral termina a linhagem. Em empate integral, a escolha usa a chave geométrica documentada em D-004 e o manifesto sinaliza revisão. As datas sem P2 permanecem sem valor na série. Áreas calculadas na superfície WGS84 por integração nas arestas lineares em longitude e latitude. O manifesto registra hashes e calendário. A coluna incorporada_km2 mede área já presente fora da região na data anterior. A coluna nova_p2_km2 mede o acréscimo fora de toda a cobertura anterior. Um resíduo de balanço acima de 1 m² interrompe a exportação. Esse limite contábil não conecta polígonos nem exclui vínculos. Geometria inválida de entrada bloqueia a operação.

O ZIP é independente dos produtos históricos. Após sucesso, inclui os indicadores retrospectivos usados no Atlas. Se a análise falhar, o arquivo de geometrias pode estar disponível sem indicadores. Consulte o estado do cálculo e o [guia de retomada](docs/HOMOLOGACAO_RETOMADA.md). O pacote compacto contém só o necessário para exportar pelo atalho ou por --patches. Para usar o painel instale a branch completa. Dados grandes precisam de memória e espaço para a entrada, os dois vetores, os temporários e o ZIP.

## Fila de processamento pelo painel
Use **Baixar patches** no catálogo ou **Adicionar à fila** em Processamento.
Cada ID mantém sua origem e ano; a exportação de patches é obrigatória. A fila FIFO continua
sem o navegador aberto enquanto o servidor Python estiver ligado. Tarefas
pendentes ficam salvas ao fechar o servidor; selecione uma tarefa para
retirá-la da fila ou baixar o ZIP quando concluir. Apenas uma execução
local por vez; uma tarefa GEE interrompida pode continuar remotamente.


## Eventos com poucas observações

Um ID com uma única data válida gera P1 e P2 e conclui a exportação.
O manifesto informa zero transições; os campos de intervalo, área nova,
incorporada e perdida ficam vazios na primeira posição da região.
Os atributos delta_area iniciais iguais a zero são uma convenção de
inicialização do GeoJSON, não uma medida de crescimento. Duas datas
na linhagem geram uma transição, com intervalo em dias reais.
Não se executa TR/IGT durante a exportação, independentemente da duração.
