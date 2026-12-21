# Landing narrativa: O território depois do fogo

**Escopo:** primeira versão integrada, no endereço \`/apresentacao/\`. O atlas científico permanece na raiz \`/\`; nenhuma API ou operação de análise foi alterada.

## Direção de arte

Publicação cartográfica contemporânea: papel mineral, pinho, tinta escura e vermelho-terra. O mapa ocupa uma área contínua e aderente à rolagem. Marcas de coordenadas, grade de leitura, relógio e legenda são elementos de navegação científica, não um mapa de relevo inventado. Tipografia Georgia/Palatino para títulos e Aptos/Segoe UI para dados. Sem fotos genéricas de incêndios e sem dependências externas de fonte.

## Storyboard

| Cena | Pergunta narrativa | Visualização e movimento |
| --- | --- | --- |
| 1 Território | Como observar transformação no tempo? | Base cartográfica estilizada, sem polígonos |
| 2 Primeiro registro | O que o satélite mapeou primeiro? | Primeiro estado P1, 09/08/2020 |
| 3 Expansão | Como surgem e se conectam manchas? | Rolagem percorre 57 estados reais do P1 |
| 4 Componentes | Por que área total não basta? | P1 acumulado, contornos de patches |
| 5 Região móvel | Como acompanhar um componente? | P2 em cor distinta e P1 contextual |
| 6 Trajetórias | Como centroide e extremos mudam? | Cinco trajetórias originais, desenhadas progressivamente |
| 7 Incrementos | Toda mudança é queima nova? | Diferenças geométricas entre observações, sem assumir frente física |
| 8 Plataforma | Como investigar em profundidade? | Acesso à aplicação científica e seis abas reais |

As cenas 3, 6 e 7 são controladas continuamente pelo scroll; o conteúdo visual pode retroceder. O botão de reprodução oferece navegação temporal automatizada independente do scroll. O botão de pular conduz à cena 8. Em \`prefers-reduced-motion\`, o autoplay é desabilitado e as transições CSS são instantâneas.

## Dados, proveniência e limitações

**Atualização de 20/12/2026:** a sequência usa os produtos atuais de
desenvolvimento, `patches-retro-1` e `indicadores-retro-3`. O conjunto
histórico progressivo permanece no histórico Git e não alimenta a página.
O evento é 24340828, fonte JRC/GWIS GlobFire v2 (MODIS MCD64A1),
57 datas de 09/08/2020 a 09/10/2020, 314 componentes-data P1,
57 posições P2, 56 transições. Todos os valores de data, área WGS84,
contagem e rank dos 57 quadros foram conferidos com a execução atual.

- **P1/P2:** publicação de patches fornecida pelo pesquisador, com hashes
  P1 `98b381e505d09e25ea1fd501f239077d62ecfc584a11ad144bed39bc7eeea0ce`,
  P2 `f7b468ace7ab86c3fc89e1bc8a3b260e8bbae9b9fa213cf944ccf56ee992d39d`,
  série `d1b084734c38109062fdb09b415ee28600f566f354955285d04bd384ba311d06`.
- **TR:** cinco descritores calculados pela rotina retrospectiva atual.
- **IGT:** diferença geométrica P2 atual menos P2 anterior, em LAEA local
  antes de simplificar; a visualização de ganho não representa somente
  novas áreas queimadas.
- **SVG:** coordenadas LAEA local escaladas uniformemente para o viewBox
  1000 × 760, com inversão do eixo vertical e simplificação de 0,75
  unidade de desenho apenas para exibição. Não medir no SVG.
  Não publicar arquivos científicos brutos. Área e contagem são da
  série publicada, não recalculadas dos desenhos.
- **Reprodução:** `python -m scripts.gerar_story_retro PUBLICACAO > frontend/public/story/24340828.json`.
  O gerador valida os dados originais, produz indicadores pelo núcleo
  atual sem escrever nas fontes, e registra assinaturas e versões.
  Os arquivos históricos, a política de reparo e a metodologia de
  produção não são modificados.
- **Limitação:** o evento permanece caso de desenvolvimento, sem
  homologação externa. A animação não interpola datas, representa
  área queimada acumulada, não frente ativa.

## Arquitetura e integração

A entrada HTML \`frontend/apresentacao/index.html\` é incluída no build Vite multipágina, sem trocar \`frontend/index.html\` ou \`src/App.tsx\`. A API FastAPI já monta a distribuição estática, servindo \`/apresentacao/\` como subdiretório HTML.

Arquivos principais:

\`\`\`
frontend/
  apresentacao/index.html           # entrada separada
  src/story/main.tsx                # React boot
  src/story/StoryPage.tsx           # cenas, scroll e mapa SVG
  src/story/story.css               # CSS isolado
  public/story/24340828.json       # geometrias e métricas derivadas
  tests/story.test.mjs              # contrato do dataset narrativo
\`\`\`

Não foram adicionadas dependências JavaScript. O MapLibre da aplicação científica continua carregado sob demanda, sem duplicação na apresentação. O JSON estático atual derivado evita requisições GEE durante a navegação.

## Executar e validar

Na pasta \`frontend\`:

\`\`\`sh
npm ci
npm run test
npm run build
\`\`\`

Em modo de desenvolvimento, \`npm run dev\` e abrir \`http://127.0.0.1:5173/apresentacao/\`. Com o FastAPI e o build publicados, \`http://127.0.0.1:8000/apresentacao/\`.

Validar no navegador: rolagem em ambos os sentidos, pausa/reprodução e botão de pular, cor e legendas de P1/P2/TR/IGT, leitura em celular, redução de movimento e retorno a \`/\`.

## Próximas melhorias opcionais

- Thumbnail real da interface científica na última cena, sem apresentar um mockup como captura;
- disponibilidade offline e chunking por intervalos se a telemetria real indicar lentidão;
- testar taxas de FPS/CLS no hardware-alvo;
- caso a landing seja aprovada como página principal, inverter os endereços em uma mudança de roteamento separada e testada.
## Evolução P2: comandos de cena e proveniência (26/11/2026)

A apresentação permite avançar/recuar entre as oito cenas por botões
acessíveis por teclado, sem perder o scrollytelling bidirecional.
A cena ativa aparece no visor cartográfico. O estado de movimento reduzido
inibe a reprodução automática, mas preserva comandos deliberados.
O prelúdio apresenta o caso Pantanal 2020. A data, a área e os componentes
aparecem junto com o primeiro perímetro. Pausar mantém a observação exibida
até retomar a reprodução, rolar a página ou selecionar outra cena.

**Histórico:** em 26/11 os 57 quadros ainda utilizavam P2 progressivo.
A revisão de 20/12 substitui somente o produto visual derivado pela
publicação retrospectiva, com proveniência acima e indicação de que
se trata de um caso de desenvolvimento. A rota da home permanece separada.

### Revisão visual e decisão de rota em 20/12/2026

O atlas continua em `/`. A narrativa permanece em `/apresentacao/` como
introdução opcional. Nenhum redirecionamento foi instalado.

Comparamos as oito cenas antes e depois em 1440 × 900 e 390 × 844.
As capturas da [linha de base](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50687232875)
e as do CI da revisão ficam nos artefatos temporários da respectiva execução.
Para reproduzir em cada revisão com backend e frontend compilados, execute
`python scripts/smoke_story.py`. As 16 imagens ficam em `artifacts/story/`.

A comparação entre as cenas 4 e 5 agora fixa a mesma observação de
03/09/2020, com 16 componentes. Antes, o avanço da data confundia a
mudança de recorte com a expansão do incêndio. A cena 6 passa a abrir
com as cinco linhas desenhadas. No celular, a legenda e os controles
ganharam espaço e o número de cena deixou de competir com o título.
Verificamos rolagem nos dois sentidos, teclado, pausa e redução de movimento.
O mapa continua uma representação derivada do caso de desenvolvimento.

Referência de desempenho local em Linux, Chromium 158.0.8127.0 sem janela,
241 quadros com rolagem de ida e volta pelas oito cenas. Para repetir com o
frontend compilado, use `python scripts/perfil_apresentacao.py`, opcionalmente
com `--chromium CAMINHO`.

| Janela | Quadros/s (rAF) | p95 entre quadros | Tempo de tarefas do renderizador | Heap JS final |
|---|---:|---:|---:|---:|
| 1440 × 900 | 60,00 | 16,7 ms | 0,863 s | 7,89 MiB |
| 390 × 844 | 59,27 | 16,8 ms | 0,646 s | 7,82 MiB |

O perfil mede callbacks do navegador e a memória JavaScript. A janela
estreita é emulada. Esses números não medem quadros físicos da GPU,
memória total do dispositivo ou desempenho num telefone real.
