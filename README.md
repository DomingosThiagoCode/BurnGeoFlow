# BurnGeoFlow

**Aquisição automatizada e exploração espaço-temporal de áreas queimadas.**

[English quick start](docs/QUICKSTART_EN.md) · [Homologação técnica](docs/HOMOLOGACAO_TECNICA.md) · [Piloto com novos eventos](docs/CATALOGO_E_PILOTO.md)

**21/12/2026 · 12/12 itens técnicos verificados offline.** Oito eventos de desenvolvimento passaram nos testes aplicáveis. A homologação do catálogo com o Earth Engine foi concluída. O [piloto com 12 novos incêndios](docs/RESULTADOS_PILOTO.md) foi concluído nas três rodadas. A comparação das direções foi possível em 158 de 163 pares P2. Apenas três eventos permitiram comparar os modelos por blocos, com resultados diferentes entre eles. O [protocolo de confirmação](docs/PROTOCOLO_VALIDACAO_E5.md) separa os casos já observados de uma futura amostra.

O [guia da confirmação interna](docs/PROTOCOLO_VALIDACAO_E5.md#como-preparar-e-executar-a-confirmação) inclui diagnóstico offline, congelamento anterior à aquisição e processamento em quatro lotes. Os [16 IDs](docs/amostra_confirmacao_e5.json) já estão definidos. O primeiro lote foi iniciado. Em caso de bloqueio de escrita no Windows depois da aquisição, veja a [retomada fora da pasta sincronizada](docs/RETOMADA_E5_LOCAL.md).

Para conferir as três rodadas salvas, use o [consolidador offline](docs/RESULTADOS_PILOTO.md#conferência-de-relatórios-recebidos). O atalho `HOMOLOGAR_GEE.cmd` serve para iniciar o piloto em uma nova instalação e pode usar a quota do projeto. Veja [limites e retomada](docs/CATALOGO_E_PILOTO.md#rodada-assistida-em-21122026).

O BurnGeoFlow reúne três partes distintas:

1. **Pipeline Python:** busca dados GlobFire v2 pelo Google Earth Engine
   (ou reutiliza entradas locais), exporta P1 conectado/P2 retrospectivo e calcula os indicadores de paisagem,
   expansão, forma e TR/IGT sobre esses mesmos produtos.
2. **API FastAPI:** entrega séries e GeoJSONs por data, mantém um índice
   reconstruível e gerencia execuções com status e logs em SQLite.
3. **Frontend React:** interface responsiva com mapa MapLibre, linha do
   tempo e seis abas de análise: Visão geral, Paisagem, Expansão, Movimento,
   Direções (rosáceas TR/IGT e dos cinco feixes) e Forma. A navegação
   modular usa uma barra de ícones compacta com expansão por hover/foco
   no desktop e menu acessível no celular.

**[Baixar patches para QGIS](LEIA_PATCHES.md)** — abra BAIXAR_PATCHES.cmd no Windows ou use o painel Processamento. P1 conectado e P2 retrospectivo são publicados no ZIP da tarefa.

**Estado científico:** os resultados calculados são análises geométricas
descritivas. Uma execução computacional bem-sucedida **não** significa
validação independente de imagens, nem comprovação de propagação física do
fogo. O painel executa P1 conectado, P2 retrospectivo e seus indicadores. O GEE exporta só P1 acumulado; o P2 é construído
localmente e não há tarefa remota P2 no fluxo de patches. As métricas são integradas ao Atlas sem executar o rastreamento legado.
Os ZIPs anteriores são analisados localmente ao abrir o ID, sem nova consulta GEE. O Atlas informa a versão dos indicadores e permite inspecionar a assinatura da publicação atual. Não substitui produto retrospectivo inconsistente por histórico. Consulte [METODOLOGIA.md](docs/METODOLOGIA.md),
[ROTEIRO.md](docs/ROTEIRO.md) e [ESTADO_EXECUCAO.md](docs/ESTADO_EXECUCAO.md).

## Instalação rápida

Requisitos: **Python 3.11+**, **Node.js 24** para a compilação inicial e Git.
### Windows (PowerShell)

Na raiz do repositório, execute o bloco abaixo.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
python iniciar_burngeoflow.py
```

### Linux (Bash)

Na raiz do repositório, execute o bloco abaixo. Se o sistema fornecer
`venv` em pacote separado, instale o pacote correspondente ao Python 3.11+.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
python iniciar_burngeoflow.py
```

Abra <http://127.0.0.1:8000>. O `requirements.txt` reúne as dependências
da API, do GEE e do visualizador. Depois de atualizar o código, reaplique
a instalação Python e reconstrua o frontend com `npm ci` e `npm run build`.
Para reabrir o app no uso diário, ative o ambiente e execute
`python iniciar_burngeoflow.py`.

O React compilado é servido pelo próprio FastAPI. Não precisa deixar o
Vite rodando em outro terminal. O app limita o serviço a
`127.0.0.1` por padrão: **não o exponha na internet**.

## Páginas e navegação da plataforma

A home narrativa está em **`/apresentacao/`**,
com oito cenas de scrollytelling sobre dados históricos de 2020. O scroll
controla 57 observações acumuladas do ID `24340828` da publicação retrospectiva atual (314 componentes-data P1, 57 posições P2). Consulte [a proveniência da apresentação](docs/LANDING_SCROLLYTELLING.md). Não é uma simulação
da frente ativa do fogo. O logotipo do atlas leva de volta à apresentação.

A aplicação científica está em **`/`**, organizada por módulos:
- **Visão geral** (`/#atlas`): mapa temporal automático para produtos atuais, áreas P1/P2, patches
  e controles de evento, data, velocidade de reprodução e camadas no
  cartão à direita. Quando ainda não há série científica, a interface
  identifica as áreas e contagens preliminares disponíveis nos atributos
  GeoJSON. Exporte a camada selecionada na data em GeoJSON e, quando
  houver série científica, baixe o CSV pelo controle da análise;
- **Paisagem, Expansão, Movimento, Direções e Forma** (`/#analise/<nome>`):
  gráficos e rosáceas. Os setores das rosáceas podem ser selecionados com
  mouse, toque ou teclado; o recorte temporal usa as datas **observadas**,
  exibe valores absolutos e percentuais, e só compartilha a escala entre
  gráficos ponderados na mesma unidade. Escolher uma transição atualiza a
  data de referência do atlas;
- **Explorar incêndios** (`/#catalogo`): busca de IDs por bioma oficial
  IBGE 2019, UF/Brasil (malha IBGE 2024), GeoJSON WGS84 ou polígono
  desenhado no mapa. Filtros por ano ou datas, margem ±N dias e cache JSON
  com opção explícita de atualizar. Contagens **na AOI** representam feições
  que intersectam a região, não a área recortada nem o total do evento;
  `Ver total` consulta o ID/ano completo separadamente;
- **Processamento** (`/#processamento`): processar P1/P2 e indicadores, exportar patches para QGIS, acompanhar a fila, consultar histórico, erros,
  logs e baixar o ZIP. Um indicador de job ativo aparece na navegação.

O catálogo apresenta **cinco eventos por página**, com busca por ID,
ordenação e navegação sem repetir consultas GEE apenas por trocar de
página. A navegação entre módulos preserva seleção de evento e data, mantendo
os jobs ativos no servidor. Use o seletor **Incêndio ativo** nas telas de análise
para alternar entre eventos disponíveis.

No catálogo, **Processar ID** solicita patches e indicadores, com ZIP para QGIS.
No painel Processamento, use **Adicionar à fila** enquanto outro ID estiver
rodando. A fila FIFO é persistida em SQLite, com uma única execução pesada
local por vez; exibe a posição e permite retirar tarefas pendentes.
O próximo ID inicia automaticamente após sucesso, falha ou interrupção do
anterior. Fechar o navegador não interrompe o processamento; mantenha o
servidor Python ligado. Se fechar o servidor, os pendentes são retomados
quando ele iniciar novamente. IDs já ativos não são cadastrados duas vezes.

Em Processamento, **Forçar interrupção** encerra o job local após
confirmação. O servidor recupera a fila ao identificar um worker
desaparecido. Antes de retomar, confira o histórico, os logs e as tarefas
remotas, pois o processamento do GEE pode continuar após a interrupção
local. Não repita o download dos IDs `24340828`
e `24194371` se já houver dados brutos locais íntegros.

## Primeiro evento e Google Earth Engine

Para o evento **24340828** (Pantanal 2020), selecione-o se já estiver
processado em `execucoes/24340828/`.

Se não houver entradas locais, a aquisição GEE exige uma conta Google com
Earth Engine e um projeto Google Cloud configurado:

```powershell
Copy-Item .env.example .env
# Configure EE_PROJECT_ID em .env
earthengine authenticate
```

No Linux, use `cp .env.example .env`, edite o mesmo campo e execute
`earthengine authenticate` no ambiente Python ativo.

Na interface, abra **Processar e acompanhar eventos**, informe o ID,
escolha origem `Automática` ou `Earth Engine`, e, se souber,
informe o ano para acelerar a consulta. O serviço acompanha estado e logs.
Para incêndios extensos, a aquisição passa a utilizar tarefas GEE **batch**
com assets temporários e checkpoint para retomada, evitando depender do
limite interativo de aproximadamente cinco minutos. Os assets são excluídos
somente após validação e gravação locais. É preciso ter permissão de escrita
nos assets de `EE_PROJECT_ID`. O GEE não oferece percentual de progresso
confiável para todas as operações.

Para escolher explicitamente o modo no terminal:

```powershell
python executar_pipeline.py --id 24340828 --patches --ano 2020 --origem gee --modo-gee lote
```

A CLI continua disponível e é recomendada para depuração:

```powershell
python executar_pipeline.py --id 24340828 --patches --ano 2020 --origem gee
python executar_pipeline.py --id 24340828 --patches --origem local
```

A CLI sem a flag `--patches` retém o fluxo histórico; não a use para
a aquisição desta fase. Uma única data gera um ZIP válido sem transições.

Opções avançadas: `--origem auto|local|gee|brutos`,
`--refazer`, `--somente-aquisicao`, `--saida`,
`--p1/--p2` e `--preparar-metodologia-v2` (somente P1 local;
gera derivados experimentais sem substituir os produtos legados).
Veja
[referência operacional detalhada](docs/REFERENCIA_OPERACIONAL.md).

## Fluxo de uso

```text
ID do evento / GEE / cache local
              |
              v
P1 (todos os componentes conectados por borda/vértice)
              |
              v
P2 (maior componente final, rastreado retrospectivamente)
              |
              v
ZIP com GeoJSON P1/P2, CSV e manifesto
              |
              v
Download no painel / QGIS
```

O visualizador lê o resultado da data e das camadas selecionadas,
sem reconstruir todo o mapa no servidor a cada interação. O banco SQLite
em `execucoes/.burngeoflow/jobs.sqlite3` contém **apenas**
informações de tarefas, não duplica geometrias.

## Desenvolvimento

**API e frontend em dois terminais** (com hot reload do Vite):

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
cd frontend
npm ci
npm run dev
```

Abra <http://127.0.0.1:5173> em desenvolvimento.
O frontend compilado abre na porta 8000, servida pela API.

**Testes:**

```powershell
python -m unittest discover -s tests -v
python -m unittest discover -s backend/tests -v
cd frontend
npm run test
npm run build
```

O GitHub Actions roda a suíte científica, os contratos da API, o caso
de referência, benchmarks e os testes/build do frontend. A comparação de
desempenho no caso do CI e suas limitações constam em
[docs/API.md](docs/API.md). O teste com os GeoJSONs reais do usuário no
Windows ainda é necessário para afirmar a qualidade da experiência.

## Estrutura

```text
burngeoflow/         Núcleo científico (aquisição, análises e auditoria)
backend/app/          API, modelos de entrada, serviços e repositórios
backend/tests/        Testes independentes de API, SQLite e distribuição
frontend/src/         Componentes React, tipos e serviços REST
frontend/tests/       Testes unitários do cliente
docs/                 Arquitetura, metodologia e decisões técnicas
scripts/              Benchmarks reproduzíveis
executar_pipeline.py  CLI científica compatível
iniciar_burngeoflow.py Inicializador do app compilado
execucoes/            Dados locais, índices descartáveis e banco de jobs (Git-ignored)
```

O visualizador anterior `visualizador.py` (Streamlit) permanece disponível para consultar resultados históricos. O fluxo de patches e o Atlas atual funcionam sem ele.

## Documentação

- [Decisões científicas D-001 a D-016](docs/METODOLOGIA.md)
- [Roteiro de pesquisa e dependências](docs/ROTEIRO.md)
- [Protocolo proposto para validação em novos eventos](docs/PROTOCOLO_VALIDACAO_E5.md)
- [Estado operacional, merges e pendências](docs/ESTADO_EXECUCAO.md)
- [Landing e proveniência dos 57 quadros](docs/LANDING_SCROLLYTELLING.md)
- [Reprocessamento v2 com checkpoints](docs/PLANO_REPROCESSAMENTO_V2.md)
- [Arquitetura e responsabilidades](docs/ARQUITETURA.md)
- [Auditoria técnica e riscos](docs/AUDITORIA_ARQUITETURAL_2026-11-12.md)
- [Backlog priorizado](docs/BACKLOG_REFACTOR.md)
- [API, SQLite e benchmark](docs/API.md)
- [Proveniência e limitações científicas](docs/PROVENIENCIA.md)
- [Manual completo do fluxo histórico/CLI](docs/REFERENCIA_OPERACIONAL.md)
- [Frontend e desenvolvimento](frontend/README.md)

Projeto acadêmico em evolução. Não substitui a aferição independente dos
produtos GlobFire/MODIS.

### Indicadores do processamento atual

O diretório de cada tarefa contém `indicadores-retro-3/`: série enriquecida,
transições P1, pontos e segmentos TR, indicadores P2, incrementos e reduções
IGT, vínculos de sobreposição dos patches, trajetórias GeoJSON e JSON com
proveniência. Novos ZIPs incluem esse diretório. A base métrica é explícita:
áreas e balanço D-005 em WGS84 integral; perímetros, forma, Jaccard e
TR/IGT em LAEA local. A divisão da paisagem é 1 − soma dos quadrados das
frações de área; fusão é um componente atual com dois ou mais ancestrais
de área positiva. São descritores da geometria, não de propagação física.
As datas P1 prévias ao início de P2 não recebem indicadores de P2.
Uma posição P2 possui forma e cinco pontos, mas nenhuma transição.
A análise não resolve calibração de tolerâncias D-013/D-014, validação
externa, seleção definitiva de indicadores nem BIC.

Polígonos inválidos na origem recebem `make_valid` somente com partes poligonais,
sem snapping ou buffer. O manifesto compara a integral dos anéis (que não
é uma área válida antes do reparo) e a diferença simétrica das variantes
linework/structure. Acima de 1 m² sinaliza revisão científica, sem bloquear
a exploração operacional. O limiar não é calibração de conectividade nem
aceitação científica do reparo.
