# Estado de execução

## 21/12/2026 · quatro lotes conferidos

A recuperação da [#78](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/78) foi confirmada na execução real. Revisão `93f958bdc93e` com [CI aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50873165216). Os dois arquivos recebidos coincidem com o manifesto registrado antes das aquisições. O [relatório da #48](RESULTADOS_E5.md) documenta 16/16 eventos, 103.573 verificações sem divergência registrada, 11 comparações e cinco séries sem cobertura suficiente. Os dados sustentam vantagem descritiva sobre P1 com representatividade em dez casos e resultado misto frente à média de treino.

Não refazer aquisições nem alterar o protocolo congelado para reproduzir a síntese. Usar o [procedimento offline](RESULTADOS_E5.md#reprodução). A #4 requer definição de licença, conferência dos materiais autorizados e preparação da distribuição com a revisão final testada. Registros anteriores abaixo.

## 21/12/2026 · primeiro lote da confirmação em andamento

[PR #77](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/77) integrado em `df78b7191620` com [CI da main aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50844576287). A execução na origem avançou pelos dois primeiros IDs e salvou o P1 de 23767802. O Windows negou acesso ao renomear a publicação e, na tentativa seguinte, ao atualizar o estado da retomada. Um ZIP de geometrias ficou sem indicadores. O log não estabelece qual programa ou permissão causou a falha.

A [retomada em base local](RETOMADA_E5_LOCAL.md) preserva a amostra, o manifesto, os resultados conferidos e as aquisições. Os arquivos do código e do protocolo que integram as assinaturas continuam na versão congelada. O ensaio sintético reproduz as duas negativas de acesso, verifica a retomada do lote 1 e a continuação do lote 2. A confirmação real e a revisão do relatório acumulado permanecem pendentes na #48. A #4 continua dependente da confirmação e dos termos de distribuição. Os registros abaixo refletem etapas anteriores.

## 21/12/2026 · preparação da confirmação interna

[PR #76](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/76) integrado em `9fed909c0bca` com [CI da main aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50842462859). Piloto encerrado nos 12 casos. A #48 segue aberta. O [procedimento de confirmação](PROTOCOLO_VALIDACAO_E5.md#como-preparar-e-executar-a-confirmação) foi ensaiado com quatro lotes sintéticos e respostas GEE simuladas. No catálogo original o diagnóstico contou 16 séries longas entre os 2.448 IDs restantes. A preparação dos quatro lotes e da comparação por evento foi autorizada, sem iniciar aquisições. A [lista e a ordem dos 16 casos](amostra_confirmacao_e5.json) estão fixadas antes da observação dos desfechos. Nenhum dos 16 foi adquirido nesta etapa.

Quando o estudo for iniciado na instalação da pesquisa, registrar o manifesto local com as versões do ambiente e anotar o hash antes da primeira aquisição. Os lotes seguintes exigem conferência dos anteriores. Basta um relatório acumulado para a revisão. A #4 aguarda o encerramento científico e a indicação de licença para distribuição. Os SQLs históricos de autoria externa foram rastreados na [proveniência](PROVENIENCIA.md). Não publicar um release enquanto essas pendências existirem.

## 21/12/2026 · piloto concluído

#75 integrada em `2577358a3601`, [CI da main aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50811237092). [Relatório dos 12 incêndios](RESULTADOS_PILOTO.md) com as três rodadas completas, 30.073 verificações de campos sem divergências, 175 posições P2, 158 direções comparáveis em 163 pares e três casos de data única. A rodada 3 teve 9.430 verificações e quatro intervalos sem ganho. O resultado dos modelos por blocos é sensível à retirada de um dos três casos elegíveis. Não tratar a média como demonstração de benefício universal.

#48 continua aberta para o [teste confirmatório interno](PROTOCOLO_VALIDACAO_E5.md). Os oito casos de desenvolvimento e 12 do piloto devem ficar separados dos novos eventos. Não há quarta rodada do piloto. Não reexecutar o GEE para obter os resultados já auditados. A #4 depende da avaliação científica e da confirmação dos direitos e licença pelos titulares. Os registros abaixo são históricos.

## 21/12/2026 · segunda rodada autenticada

#74 integrada em `cea6609ac923` com [CI da main aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50804639405). As duas rodadas do [piloto](RESULTADOS_PILOTO.md) têm 8/12 eventos conferidos, 20.643 comparações sem divergência, 104 pares direcionais em 105 pares P2 e dois eventos sem par temporal. No 24341273 ocorreram três reparos após projeção. Apenas dois eventos permitiram comparar os modelos por blocos. O erro diminuiu em um caso e aumentou no outro. O método permanece inalterado.

Próxima ação em #48, [rodada 3](CATALOGO_E_PILOTO.md#continuação-do-piloto) na mesma instalação e consolidação dos três relatórios. Não combinar os oito casos de desenvolvimento com a amostra do piloto. #4 continua aguardando a avaliação científica e a confirmação de direitos e licença. Os registros abaixo são históricos.

## 21/12/2026 · primeira rodada autenticada

#73 integrada em `34ce0f306712`, [CI da main aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50787887581). [Evidência do operador e análise da rodada](RESULTADOS_PILOTO.md). A #31 foi encerrada após conferir as três consultas e releituras. Restam #48 e #4. O piloto tem quatro eventos conferidos, 8.355 comparações sem divergência, 46 pares direcionais e uma ausência por ganho vazio. Os relatórios ficam fora do Git. A conferência dos ZIPs foi executada na origem. O registro do catálogo autenticado também atende à pendência operacional de GEE da #4. Faltam validação científica e confirmação da licença.

A próxima ação é [executar a rodada 2](CATALOGO_E_PILOTO.md#continuação-do-piloto) na mesma instalação, mantendo o controle SQLite, a primeira rodada e as publicações. A ferramenta de consolidação é separada e não modifica o código assinado pelo piloto. O campo `execucoes_iniciadas` no manifesto registra a situação no sorteio. Não atualizar o manifesto em função dos resultados. Os registros abaixo são históricos.

## 21/12/2026 · situação antes da primeira rodada

[Checklist técnico offline concluído](HOMOLOGACAO_TECNICA.md), 12/12 no lote fornecido. Integrações na main de #67 (`72f099164bf9`), #68 (`2f71820a545b`), #69 (`38dac53f014a`), #70 (`da7582991760`), #71 (`28f414fbe6de`) e #72 (`f083fc6a7067`). A última corrigiu o foco do menu e passou nas quatro verificações do [CI](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50786373696). Encerradas #2, #34, #44, #45, #46, #47 e #50. Os registros abaixo desta seção são históricos.

A próxima ação em ambiente com OAuth do Earth Engine e projeto configurado é executar [a primeira rodada do piloto](CATALOGO_E_PILOTO.md) com `HOMOLOGAR_GEE.cmd` e conferir `execucoes/homologacao_piloto/rodada-1.json`. #31 exige consultas reais aos três recortes e cache conferido. #48 exige eventos novos e avaliação confirmatória. Até este registro não houve aquisição dos candidatos. #4 depende de validação autenticada, avaliação científica e confirmação de direitos para licenciar o projeto. Não publicar credenciais, perímetros, páginas, ZIPs ou logs privados. Os oito incêndios anteriores ficam excluídos das rodadas.

## 20/12/2026 · confronto científico e instalação

#70 em da7582991760 e #71 em 28f414fbe6de. O atalho Windows foi testado em ambiente limpo no CI. Em Linux, ambiente compacto vazio, pip check, cinco testes e ZIP do 24340828 concluídos. O [confronto IGT e BIC](CONFRONTO_IGT_E_BIC.md) registra a Figura 3, 96 cenários e a sensibilidade a reparos. A avaliação não sustentou adotar fases oficiais. O Atlas explicita a concentração por data e a revisão de reparos. O piloto em novos eventos aguarda fonte compatível e autenticação.

## 20/12/2026 · catálogo e piloto

#69 integrada em 38dac53f014a, #47 encerrada. #31 e #48 têm [evidências de recorte, cache e seleção](CATALOGO_E_PILOTO.md). Faltam consultas autenticadas de UF, Brasil e AOI e dados diários dos novos IDs. Não usar os oito casos como validação independente. #46 e #4 continuam em andamento.

## 20/12/2026 · cadeia completa e avaliação E4

A #68 está na main em 2f71820a545b. #2, #34, #44, #45 e #50 foram encerradas. [Cadeia completa e RSS](HOMOLOGACAO_RETOMADA.md) verificados nos oito casos. [E4](AVALIACAO_TR_IGT_E4.md) avaliou 268 pares direcionais e quatro séries com blocos suficientes. Continuação em #31 (catálogo), #46 (fonte original e segmentação), #48 (novos eventos) e #4 (distribuição). A manutenção das issues concluídas é um item administrativo distinto de validar a metodologia em dados independentes.

## 20/12/2026 · retomada, proveniência e ancestralidade

#66 e #67 integradas. #50 encerrada com a apresentação separada do atlas. A revisão do núcleo preserva as entradas e distingue checkpoints de uma publicação completa. [Resultados e comandos de reprodução](HOMOLOGACAO_RETOMADA.md) para #2, #34, #44 e #45. Não repetir aquisição dos casos de desenvolvimento. A conferência das respostas do GEE arquivadas não testa uma nova autenticação, os recortes da #31 ou a generalização da #48. Os estados históricos abaixo não representam o backlog atual.

## 20/12/2026 · verificação matemática (revisão proposta após #65)

A PR #65 foi integrada em `f7bedb06f7c6086a97029a614eb37595021750ae`;
#3 encerrado após verificação. A versão atual é `patches-retro-1` +
`indicadores-retro-3`. A nova auditoria independente da álgebra e
reprojeção conferiu 141.457 campos de oito incêndios, zero divergências,
incluindo 8.906 patches e 273 transições TR/IGT. Novos testes verificam
detecção de adulteração e recuperação de falha de escrita do cache.
Ver [validação matemática](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md).
Não se alteraram parâmetros nem dados. **Checklist técnico offline:
11/12, condicionado à integração desta revisão.** O item de issues
permanece aberto; as pendências científicas e externas não equivalem a
falhas numéricas. Não é E5 nem homologação física.

Os registros das seções históricas abaixo descrevem versões anteriores,
não instruções vigentes. Na data deste registro, as issues abertas eram #2, #4, #31,
#34, #44, #45, #46, #47, #48 e #50. Não reabrir #3 nem reexecutar o
pipeline histórico para conferir estes oito incêndios. As próximas
prioridades são evidência autenticada GEE, decisões quantitativas de
reparo/desempate, seleção de indicadores/BIC e avaliação E4, retomada
granular/desempenho e só então campanha E5 independente.

## 20/12/2026 · consolidação operacional (revisão proposta)

PR #64 integrada em `dd6e819fc895`. Esta revisão migra a narrativa
estática para o P2 retrospectivo atual (57 datas, 314 componentes-data),
informa as versões e reinsere a inspeção sob demanda no Atlas.
O endpoint de diagnóstico inspeciona a publicação atual sem chamar
o orquestrador histórico; uma publicação com artefato perdido ou série
sem assinatura/ZIP não pode cair em resultados históricos. Inspeção
offline dos oito IDs: fontes verificadas, todas disponíveis; caches
atuais v3 não estavam nos arquivos originais fornecidos, portanto
mostrados como pendentes antes de abrir o ID (sem recálculo pelo diagnóstico).
Valores dos 57 quadros conferidos com a série v3 auditada.
As decisões D-013/D-014, modelo de erro BIC e E5 seguem pendentes;
não foram fixados critérios científicos nesta revisão.


## 20/12/2026 · terceira auditoria offline (revisão proposta)

PR #63 integrada em `68eb84fb`. Comparação BIC de P1 em quatro cenários
sobre oito incêndios, sem piso de SSE, e análise de sensibilidade de forma
aos 367 reparos LAEA; resultados em
[AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md).
Dependência dos resíduos e instabilidade das quebras impedem homologação
de uma regra temporal definitiva. Nenhuma mudança do painel, geometria
ou decisão científica nesta revisão.

## 20/12/2026 · segunda auditoria offline (revisão proposta)

PR #62 integrada em b7d5b367a1105cee473860d255720577eb2623aa.
Repetição integral offline dos oito IDs na versão retro-2 com hashes
idênticos; 8.855 vínculos WGS84 conferidos independentemente. Revisão
retro-3 propõe razões TR, direção do centroide do ganho, resíduos IGT,
proveniência e painel de forma. Comparação de reparos LAEA identifica
367 reparos, 204 acima do limiar preexistente e sensibilidade de perímetro
no P2 de 24194371 (29/10/2020). Evidências e próximos passos em
[AUDITORIA_INDICADORES_2026-12-20.md](AUDITORIA_INDICADORES_2026-12-20.md).
Nenhuma nova tolerância ou política de reparo foi aprovada.

## 20/12/2026 · auditoria offline das execuções reais (revisão proposta)

Oito IDs distintos auditados sobre as publicações atuais, com cobertura P1,
ancestralidade P2 e D-005 recalculados. A falha de interseção no grande evento
24194371 foi reproduzida e tratada por identidade de contenção verificada,
sem ampliar tolerâncias; os oito cálculos locais concluíram. Ver
[AUDITORIA_EXECUCOES_2026-12-20.md](AUDITORIA_EXECUCOES_2026-12-20.md)
para evidências, comandos, checklist e limitações. Nesta revisão, nenhum
issue é encerrado nem se declara homologação científica externa.

## 20/12/2026 · indicadores sobre os patches atuais

A aquisição somente P1 permanece inalterada. O pipeline agora deriva
paisagem, vínculos temporais, forma e TR/IGT do P1 por contato e do P2
retrospectivo, sem reproduzir o rastreamento progressivo. Uma posição P2
é uma análise espacial válida, sem transição. Os produtos anteriores
podem ser analisados localmente ao abrir o ID. O mapa abre por padrão
para os novos produtos. Isso não equivale à homologação científica
externa nem à conclusão de D-011–D-016.

## 20/12/2026 · exportações atuais visíveis no Atlas

O repositório de leitura seleciona a publicação de patches mais recente
por ID, sem misturar tabelas históricas. O mapa e as análises de paisagem
e expansão leem a série WGS84; as abas TR/IGT/forma indicam indisponibilidade
quando a metodologia atual ainda não gerou esses produtos. O painel
organiza fila, histórico recente, ações de abrir/baixar e logs sob demanda.
O usuário confirmou aquisição GEE real de 24777166 com código 0; os
ZIPs fornecidos de 24777166 e 24777162 contêm uma observação cada.

## 20/12/2026 · aquisição remota exclusivamente P1 no fluxo de patches

A CLI --patches solicita somente P1 remoto, nos modos interativo, lote
e fallback após timeout. O grafo remoto não cria estados do rastreador
progressivo; o P2 é calculado somente após a construção local dos patches
conectados. A revalidação de brutos aceita exclusivamente P1, incluindo
os P1 históricos assinados. Checkpoints e diagnósticos P1-only separados
evitam misturar sessões legadas. Não altera os produtos históricos ou
a CLI científica antiga. A homologação GEE autenticada permanece pendente.

## 20/12/2026 · painel exclusivamente de aquisição

Painel e API executam apenas --patches. As tarefas pendentes antigas
são atualizadas na inicialização; histórico e execução ativa preservados.
Um evento com data única publica P1/P2, série e manifesto com zero
transições e campos temporais não aplicáveis. O P2 remoto intermediário
da aquisição existente não é utilizado no ZIP. O Atlas histórico não
integra ainda os novos derivados e não é reexecutado pelo painel.

## 20/12/2026 · fila FIFO operacional

A fila de execução local usa SQLite v2 com backup automático v1, modo patches
persistido, prevenção de duplicatas ativas e reserva transacional de um worker.
O despachante avança sem navegador enquanto o servidor estiver ligado. O
catálogo solicita exportação de patches; o painel mostra posições e remoção.
Quatro testes locais direcionados passaram (incluindo 30 pedidos, 16 despachos
concorrentes, subprocessos reais com CLI sintética e falha, migração/reabertura).
Testes da API e smoke Chromium foram ampliados para CI. A aquisição GEE
autenticada e homologação no Windows permanecem pendentes; nenhuma alteração
à metodologia científica.

## 19/12/2026 · exportação de patches

PR #58 integrada em 30e5d86 (grafo e calendários experimentais). A opção padrão do painel na #61 chama --patches. Para Windows, abra BAIXAR_PATCHES.cmd. O ZIP usa geometria de origem e áreas por integral WGS84. O validador preserva as versões LAEA anteriores. As duas rotinas têm proveniências distintas. A análise completa do Atlas ainda é legada.

Dados locais de desenvolvimento (P1 componentes-data / datas P2): 24340828 = 314 / 57, 24194371 = 7.569 / 125. Download testado via API no primeiro caso. Pendências: conferir aquisição GEE autenticada e homologar Windows. Ver LEIA_PATCHES.md. Histórico anterior abaixo.

> **Última reconciliação:** 29/11/2026, GitHub e checkout local verificados em `bf1eba3`.
> **Tipo:** fotografia operacional que DEVE ser reconciliada com issues, PRs, commits e arquivos a cada nova sessão.
> **Regra:** `main` ≠ PR aberto ≠ experimento validado ≠ conclusão científica.
> **Ponto de entrada para agentes:** [AGENTS.md](../AGENTS.md), [COORDENACAO_AGENTES.md](COORDENACAO_AGENTES.md), [METODOLOGIA.md](METODOLOGIA.md) e [ROTEIRO.md](ROTEIRO.md).

## Auditoria de 29/11/2026

- A referência canônica é `main` em `bf1eba3`. As PRs #49, #51, #52, #53, #54 e #55 estão mescladas em `af99a2e`, `2e5781c`, `327fee2`, `5fbc82f`, `07b701b` e `bf1eba3`, respectivamente. O patch cumulativo de cada branch coincide com o squash pelo `git patch-id --stable`. A [PR #55](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/55) disponibilizou o seletor global e preservou a aba ativa ao trocar de incêndio.
- O GitHub tinha 48 branches antes dos envios e nenhuma PR aberta. As issues #40, #41, #42 e #43 seguem fechadas. Permanecem abertas #2, #3, #4, #31, #34, #44, #45, #46, #47, #48 e #50.
- `agente/integracao-e2` em `148471e` diverge da main por 12 commits de um lado e 53 do outro. Já foram incorporados por squash diagnóstico, aquisição, preparação experimental, checkpoints e balanço D-005. O histórico ainda guarda medições e alternativas científicas. `investigacao/d013-d014-faces` em `7c65c50` estende essa branch em quatro commits de diagnóstico experimental. A política de atribuição de faces, o significado dos contornos reprojetados e as tolerâncias quantitativas seguem pendentes de aprovação.
- `codex/issue-34-indice-vizinhanca` teve a otimização STRtree incorporada na #52. `fix/escalabilidade-cientifica` é ancestral da main via #35. As alternativas em `codex/issue-44-diagnostico-linhagens`, `fix/tr-igt-consolidacao-topologia-p2` e `feat/catalogo-paginacao-readme` foram avaliadas frente aos fluxos atuais, que já têm diagnóstico, integração legada e catálogo paginado. O antigo commit `947a82c` foi localizado na branch local `agente/46-balanco-experimental`. A base atual já contém balanço D-005. A reaplicação integral desse protótipo não é necessária.
- Software frontend `0.1.0` coincide no pacote e no lockfile (formato 3), confirmado por `npm ci`. As dependências Python continuam definidas por faixas. Os manifestos registram campos de proveniência conforme o fluxo e a versão. A versão experimental auditada da #58 registrava a versão, hashes de arquivos e SHA do módulo principal, mas o manifesto não identificava o CRS LAEA efetivo, versões de bibliotecas ou todos os módulos importados. A versão de produto experimental separa os derivados em diretório próprio.
- O P1/P2 legado de **24340828** está disponível em duas cópias locais de conteúdo idêntico (978/57 feições, 57 datas). O bruto GEE dos dois eventos e o P1 de **24194371** estão ausentes do checkout atual. A [evidência histórica em `148471e`](https://github.com/DomingosThiagoCode/BurnGeoFlow/blob/148471e/docs/ESTADO_EXECUCAO.md) registra equivalência da revalidação offline dos GeoJSONs históricos e sobreposição de cerca de 1,190236657 m² nos sucessores 3 e 83 do rank 97. Ela já existia no P1 exportado, antes da regularização local. A origem dentro da cadeia remota continua indeterminada.
- A regressão da base aprovou 195 testes do núcleo, 32 de backend, 8 de frontend, build, orçamento do bundle e smoke da landing. O Chromium 156 do sistema foi usado porque o download do navegador Playwright retornou HTTP 403. No smoke do Atlas, a barra lateral interceptou o botão de busca após clique no módulo, em `scripts/smoke_browser.py:220`. Com retirada explícita de foco em uma execução diagnóstica, o restante do smoke passou. A auditoria independente de #40/#43 também passou em desktop e mobile.
- Os endpoints `/api/health`, `/`, `/apresentacao/` e os contratos de visão geral, série, análise, transições, estado, dados por data, geometria e CSV de 24340828 responderam HTTP 200. O catálogo passou 15 testes offline. O túnel HTTP retornou 403 antes de acessar a malha oficial IBGE, e a homologação autenticada GEE permanece pendente.

### Entregas da sessão e critérios pendentes

| Issues | Evidência e estado | Próxima ação |
| --- | --- | --- |
| #2 e #34 | [PR #57](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/57), `e0b0d82`. Na revisão auditada, a verificação de brutos assinados, a invalidação persistente e o tempo por etapa tinham [CI verde](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/46323879565). A auditoria reproduziu a troca de SHA-256 entre leitura e publicação. O HEAD remoto `9be9d71` vincula leitura, hash e diagnóstico ao mesmo conteúdo e revalida os brutos antes e depois da troca dos publicados. Passaram 37 testes locais direcionados, incluindo as duas regressões de concorrência. [CI do HEAD](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/46327349896) aprovada. | Conferir equivalência GEE/local autenticada e medir regressão integral v2 nos dois eventos quando os insumos e a política topológica estiverem disponíveis. |
| #3, #44, #45, #46 e #47 | [PR #58](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/58), `b8050c1`. Grafo temporal P1, retrospectiva com rastreabilidade, série experimental com calendário próprio do P2 e D-005. Protocolo E3/E4 incluído. A auditoria independente apontou os bloqueios descritos abaixo. O HEAD remoto `3765a7f` passou 23 testes direcionados. O caso real bloqueia antes da publicação. A revisão acrescenta a base de cálculo e os contatos sem área no diagnóstico de fim do retrospecto. | Aprovar D-013/D-014 e empate residual D-004, recuperar P1 histórico pelos hashes, definir base métrica LAEA, completar TR/IGT e aprovar modelos e critérios BIC antes da regressão integral. |
| #31 | Auditoria de filtros, paginação e cache offline. Acesso ao ZIP oficial IBGE retornou 403 pelo túnel, e a homologação GEE não foi executada. | Verificar UF, Brasil e AOI desenhada com fontes oficiais e GEE autenticado no ambiente de homologação. |
| #40, #41, #42 e #43 | Fechadas e auditadas. Paginação, navegação, README e sete rosáceas conferidos por revisão e testes direcionados. | Usar o diagnóstico de foco acima na próxima revisão de acessibilidade do Atlas. |
| #50 | [PR #59](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/59), `b7a5476`. Os controles do mapa precedem os links da última cena na ordem de foco. O smoke com Tab, Shift+Tab e Enter passou no Chromium em desktop e mobile. Passaram também oito testes frontend, build e orçamento do bundle. | Aferir desempenho no aparelho de referência, substituir quadros históricos após homologação do P2 e decidir se a apresentação vira homepage. |
| #4 e #48 | [PR #56](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/56), `0fb93e5`. Instalação Linux/Windows, guia em inglês e protocolo preliminar E5. A [CI](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/46323738092) passou nos três jobs no SHA indicado. A auditoria recomendou aprovação documental, ainda sem aprovação formal. | Após E2–E4, congelar critérios confirmatórios, excluir os casos de desenvolvimento, executar a amostra aprovada e resolver licença/proveniência antes da distribuição científica. |

O registro anterior relata 206 testes de núcleo e 32 de backend em uma execução combinada. A composição de commits e o log completo daquela execução não foram localizados, portanto os totais não verificam uma PR isolada nem os HEADs corrigidos. Para **24340828**, em pasta isolada, o legado concluiu as oito etapas em 84,670 s (RSS individual máximo de 123.324 KiB) e reutilizou as oito em 0,132 s. A preparação experimental do P1 versionado gerou 369 feições P1, 57 feições P2, 56 transições P1, 366 arestas de área positiva e 56 balanços. A integração experimental leu as mesmas 57 datas de P1 e P2 por SHA-256. Os resultados originais foram preservados.

Na revisão auditada da #58 (`b8050c1`), o GeoJSON experimental de **24340828** apresentou autointerseção em 80 de 369 feições P1 e 55 de 57 feições P2. O auditor também reproduziu a perda de contato por vértice ao projetar um caso sintético, a aceitação de um P2 disjunto do componente P1 de referência e a aceitação de um balanço D-005 que não fechava. As contagens da preparação histórica são descritivas. A revisão corretiva segue sem homologação real e os resultados auditados não substituem os produtos históricos.

A evidência histórica de **24194371** permanece em `148471e` e no diagnóstico recuperado na PR #58. Os P1 históricos anexados apresentaram autointerseção sob projeção LAEA por cordas. Avaliar origem, conservação de cobertura e estabilidade do grafo antes de aprovar reparo, densificação ou partição. A validação confirmatória E5 aguarda os resultados E2–E4 e a definição da amostra independente.

### Verificação combinada das correções da auditoria

O teste combinado desta rodada usou a #58 `3765a7f5dec934c6158e2551ffc46397c504e25e` e a #57 `9be9d71c895ca79bb12992a9403277c7c5518b73`. A composição foi criada em worktree isolada com `git merge --no-ff 9be9d71` a partir de `3765a7f`. O commit local de verificação foi `7e6269c` e sua árvore é `4e347a32f5f942d82e1982e845321696d9a2a9a5`. Foram usadas cópias locais dos GeoJSONs legados e dos artefatos de regressão de 24340828.

| Comando | Resultado | SHA-256 do log local |
| --- | --- | --- |
| `python -m unittest discover -s tests` | 214 aprovados em 27,247 s | `74bd76d30cf33d4bb23494263a276a0c12de248f1a70d5b2ad7e9680659d5f11` |
| `python -m unittest discover -s backend/tests` | 32 aprovados em 0,358 s | `ce4dc24245e3cad78c8bbb2831ae57746ab5d96c198b9ee6a7a4aef77b1da9c0` |

Logs em `/workspace/scratch/auditoria-combinada`. A composição representa esses dois HEADs e é independente da contagem histórica 206 + 32. A regressão combinada verifica o software com os insumos disponíveis, enquanto a preparação v2 real de 24340828 ficou bloqueada na exportação em 11/08/2020, rank 1, com apenas estado e diagnóstico. A #58 segue em rascunho.

**Retomada:** manter #58 bloqueada para integração científica. Definir a representação métrica canônica e critérios separados para equivalência espacial da exportação, erro areal e estabilidade de contatos. A publicação segura do P1 quando o retrospecto P2 falha ainda precisa de estado próprio no manifesto e nos consumidores. O painel também precisa distinguir uma pasta de versão anterior disponível da versão atual pendente. Tratar esses contratos antes de rodar novamente os dois casos completos.

## Marco de interface P2 (26/11/2026): PR #54 integrada

**[PR #54](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/54) MESCLADA na main** via squash no commit [`07b701b`](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/07b701b81cf2d2115fedaa961c24eb28575ab020). A [CI da branch no HEAD `5fca29ee`](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45853927468) aprovou frontend (TypeScript, build e Chromium para atlas e landing), API e regressão científica. [CI da main após o merge](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45854298004): verificar conclusão no GitHub; merge aprovado não substitui verificação pós-merge.

- **#40:** catálogo com cinco eventos por página, busca/ordenação global, controles de primeira/última/anterior/próxima; sem consulta GEE ao paginar. Testado no Chromium com oito registros sintéticos.
- **#43:** módulo `/#catalogo`, `/#processamento`, `/#atlas` e `/#analise/<nome>`, rail compacta expansível por hover/foco sem reflow, drawer mobile, cartão temporal à direita e estado de jobs mantido entre navegações. Sem carregar WebGL antes de abrir o mapa.
- **#42:** sete rosáceas selecionáveis com 16 setores, teclado/hover/toque, peso absoluto e percentual, filtro temporal, média/concentração circulares e escalas comuns apenas entre unidades compatíveis. Se houver coordenadas de pontos do produto Etapa 4, a seleção de TR pode realçar um segmento real no mapa. Testes unitários e Chromium; não modifica fórmulas científicas.
- **#41:** README alinhado a páginas/rotas, instalação, logs, catálogo, processamento e distinção dos produtos históricos versus v2 experimental.
- **#50, parcial:** cena anterior/próxima acessível, identificação de cena e aviso da proveniência P2 progressiva histórica. **Ainda pendente:** atualização e validação científica dos quadros P2 retrospectivos, avaliação visual/performance em equipamento local e decisão de homepage.
- **#31, parcial:** catálogo com UF/Brasil/AOI já integrado na #49, mas **homologação IBGE/GEE real continua pendente**. Nunca encerrar somente com mocks.

**Regra para Codex:** Não recriar os componentes de interface #40/#41/#42/#43 nem abrir PR para a mesma funcionalidade sem bug reproduzido. Os dados brutos e produtos dos IDs 24340828 e 24194371 não foram reprocessados nem baixados nesta entrega. Issues científicas #2/#3/#34/#44/#45/#46/#47 seguem no seu fluxo separado.

## Marco de integração seguinte (26/11/2026): catálogo e E2 experimental integrados

- **[PR #49](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/49) MESCLADA** no commit [`af99a2e`](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/af99a2e69f5590ec1f99416a32a0e5b9dbb1f654). UF/Brasil com malha IBGE, desenho de AOI e cache, com [CI da main aprovada](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45848420608). **Issue #31 permanece aberta** somente pelos requisitos ainda não homologados com IBGE/GEE reais e eventuais critérios restantes.
- **[PR #52](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/52) MESCLADA** no commit [`327fee2`](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/327fee2c282178b16866aa05696e5b20cb10105c), depois da [CI completa do conjunto integrado aprovada](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45849937965). P1 conectado por contato usa união de cobertura (sem somar área compartilhada duas vezes); gera auditoria de `Σ áreas − área da união` e mantém ranks de origem. P2 retrospectivo, balanço D-005 por calendário P2, hashes dos produtos e painel de checkpoints estão **na main em modo experimental/versionado**, sem substituir a execução antiga. Otimização STRtree para vizinho mais próximo da branch `codex/issue-34-indice-vizinhanca` também entrou nessa PR.
- **Evidência científica versus teste:** os testes automatizados do merge provaram contratos sintéticos, não a execução v2 ponta a ponta em 24340828/24194371. Reprojeção WGS84/LAEA, geometrias inválidas, critérios quantitativos D-013/D-014 e integração integral TR/IGT seguem pendentes. **Issues #3/#34/#44/#45/#46/#47 não são fechadas por esse merge**.
- **CI da main após #52:** [workflow](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45850186229). Consultar o status final; não presumir verde por haver CI aprovada antes do merge.
- **A branch `agente/integracao-e2` contém histórico e trabalho do Codex, mas é anterior aos merges atuais.** Reconciliar diferenças, não importar os 53 commits indiscriminadamente. O commit mencionado `947a82c` não foi localizado no remoto durante a auditoria anterior.

> Abaixo constam registros históricos de quando #49/#51/#52/#53 eram PRs abertas. **Este marco prevalece para o estado atual.** Alterações científicas adicionais devem atualizar o estado em marcos verificáveis.

## Marco de integração de 26/11/2026: entregas efetivas na main

- **[PR #53](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/53) MESCLADA** por squash no commit [`5fbc82f`](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/5fbc82f347812e8b37d38aeb3794ef66815c321f). GEE: validação pré-cache, preservação de página corrompida e hash SHA-256 de brutos/publicados. [CI da main após #53 aprovada nos três jobs](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45846590746). **Issue #2 segue aberta**, pois equivalência remota GEE/local não foi comprovada.
- **[PR #51](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/51) MESCLADA** por squash no commit [`2e5781c`](https://github.com/DomingosThiagoCode/BurnGeoFlow/commit/2e5781cb0cc92fd9e4a4d01a7df0b6a943429c9e). Diagnóstico em etapa de linhagens, com interseção duplicada, ranks e arquivo de evidência sem alterar geometrias. [CI da main após #51](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45846849159): verificar conclusão antes de anunciar resultado. **Issue #44 segue aberta**, pois não existe reparo topológico científico homologado.
- **[PR #49](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/49) aberta e DRAFT:** catálogo ampliado (UF/Brasil/AOI desenhada), CI aprovada na branch; requer reconciliação com o HEAD da main e testes reais IBGE/GEE. O GitHub retornou mergeabilidade `unknown` na consulta deste marco: **não afirmar conflito como comprovado** até nova verificação. O catálogo por bioma já existia na main.
- **[PR #52](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/52) aberta e DRAFT:** P1/P2 v2 e checkpoints experimentais; CI na branch não equivale à integração científica. A branch `agente/integracao-e2` tem contratos/trabalho posteriores e divergiu da PR; comparar antes de qualquer merge.
- **Nenhum outro PR ou issue criado por causa destes dois merges.** A investigação de faces `investigacao/d013-d014-faces` é experimento segregado, não correção aprovada nem produto de produção.
- **Nada de reaquisição GEE dos IDs 24340828 e 24194371** sem confirmação de ausência/corrupção dos insumos locais. Os dois casos ainda aguardam reprocessamento integral na metodologia nova.
- **Outras evidências remotas:** `agente/integracao-e2` em `148471e` com CI verde; `947a82c` não localizado remotamente na última investigação, pode existir apenas no workspace original do Codex.

> Esta seção é o estado pós-merge. Notas históricas abaixo devem ser interpretadas conforme este marco, nunca como prova de PR ainda aberta.

## 0. Resumo executivo, sem ambiguidades

1. **A metodologia científica D-001 a D-016 está documentada e conceitualmente aprovada**, mas sua implementação integral e validação NÃO estão concluídas.
2. **A `main` ainda executa o pipeline científico legado:** P1 sem o agrupamento por contato da D-002 como produto oficial e P2 progressivo a partir do maior componente inicial, incompatível com a D-001. NÃO declarar saída antiga como resultado da nova metodologia.
3. **PR #52 (MESCLADA na `main`):** pré-processador P1 conectado/P2 retrospectivo, auditoria de cobertura, balanço D-005 e checkpoints. O fluxo permanece experimental e não integrado a todas as etapas finais; NÃO permite reprocessamento científico completo.
4. **PR #51 (MESCLADA na `main`):** diagnóstico da falha topológica de linhagens do ID 24194371. Não contém correção científica da causa.
5. **PR #49 (MESCLADA na `main`):** catálogo por UF/Brasil e AOI desenhada; faltam homologação remota de limites IBGE e GEE autenticado.
6. **Landing narrativa:** primeira versão JÁ EXISTE na `main`, em `/apresentacao/`. Issue #50 trata da evolução e homologação, NÃO de criar outra landing do zero.
7. **Não reexecutar aquisição GEE dos IDs 24340828 e 24194371** só para testar uma mudança de pipeline. Primeiro localizar/verificar os insumos locais e seus hashes. Não presumir que os arquivos locais estão presentes nesta sessão.

## 1. Estado da `main` (comprovado pelos arquivos do repositório)

| Área | Já na `main` | Ainda NÃO é |
| --- | --- | --- |
| Aquisição | Consulta GlobFire v2/GEE, caminhos interativo e batch, cache/retomada, verificação de páginas e hashes de arquivos (#53), P1/P2 legados | Equivalência autenticada GEE/local não concluída; metodologia P2 retrospectiva |
| Orquestrador | `executar_pipeline.py`, oito etapas, `execucao.json`, hashes das entradas, assinatura de código e reaproveitamento de etapas | Motor integralmente atualizado à D-001/D-002, auditoria completa de perdas/versões ou retomada fina de todos os subpassos |
| API | FastAPI, leitura de eventos/GeoJSONs/séries, jobs SQLite/logs e inspeção de hashes/checkpoints por ID (#52) | Reprocessamento completo v2 orquestrado automaticamente |
| Atlas | React/TypeScript, mapa, P1/P2 legados, séries e indicadores, execução por ID | Navegação final modular (#43), rosáceas interativas (#42), design definitivo |
| Catálogo | Consulta leve por bioma/UF/Brasil/desenho, filtro temporal, cache JSON e encaminhamento para processamento (#49) | Homologação real com GEE/IBGE; paginação de 5 por página (#40) |
| Landing | `frontend/src/story/`, `frontend/public/story/24340828.json`, oito cenas em `/apresentacao/` | Homepage definitiva, dados P2 revisados, design final da issue #50 |
| Testes | CI de API, frontend, Chromium, regressão do código legado | Validação independente de satélite, execução científica v2 completa nos dois casos |

Documentos de referência já existentes: `docs/ARQUITETURA.md`, `docs/REFERENCIA_OPERACIONAL.md`, `docs/PROVENIENCIA.md`, `docs/LANDING_SCROLLYTELLING.md` e `docs/BACKLOG_REFACTOR.md`.

**Atenção:** existência de teste automatizado aprovado ou visualização bonita NÃO prova validade física das observações MODIS nem validade científica dos indicadores.

## 2. Histórico de trabalho desenvolvido antes dos merges: NÃO duplicar

| PR e issue(s) | Branch e HEAD inspecionado | Entrega técnica efetiva | Evidência CI no HEAD | O que NÃO foi entregue |
| --- | --- | --- | --- | --- |
| [#52](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/52), issues #3/#45/#34/#46 (parcial) | `feat/e2-metodologia-v2-checkpoints`, `79c42fb8` | `processamento/metodologia_v2.py`: agrupamento P1 por contato e P2 retrospectivo, bloqueio de sobreposições; `--preparar-metodologia-v2` só local; derivados versionados; manifesto e progresso por data; SHA do código/insumos/saídas; API `/api/events/{id}/pipeline-status`; `frontend/src/components/PipelineStatusPanel.tsx`, testes. | [Aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45830497673) | Pipeline v2 oficial; TR/IGT e integração adaptados à duração menor de P2; recuperação completa de checkpoints; validação nos dois IDs reais; tratamento científico definitivo de todas as inconsistências |
| [#49](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/49), issue #31 | `feat/31-catalogo-completo-aoi`, `3ebdc062` | Limites estaduais e Brasil IBGE 2024, cache de malhas, seleção de UF, polígono desenhado via `AoiDrawMap.tsx`, filtros e testes de contrato | [Aprovado](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/45822318498) | Homologação dos arquivos oficiais reais/consultas GEE para novas AOIs; integração/merge; paginação #40 |

**As PRs #49, #51, #52 e #53 do histórico acima estão MESCLADAS na main.** O texto e a tabela são registros de estágio anterior. CI verde não equivale a validação científica ou autorização para substituir produtos legados.

### Arquivos com provável colisão

- A `main` agora contém o diagnóstico da #51 em `burngeoflow/processamento/linhagens.py`; novos desenvolvimentos nesse arquivo devem preservar a instrumentação.
- PR #52 usa `executar_pipeline.py`, `burngeoflow/processamento/metodologia_v2.py`, `backend/app/api/routes.py`, `backend/app/services/estado_pipeline.py`, `frontend/src/components/JobsPanel.tsx`, `PipelineStatusPanel.tsx` e `frontend/src/atlas-theme.css`.
- PR #49 usa `backend/app/api/catalogo.py`, `burngeoflow/aquisicao/catalogo.py`, `limites_ibge.py`, `frontend/src/components/CatalogoPanel.tsx`, `AoiDrawMap.tsx` e `atlas-theme.css`.
- **Colisão real de CSS:** PRs #49 e #52 alteram `frontend/src/atlas-theme.css`. Integração sequencial e resolução manual são necessárias.
- **Colisão científica potencial:** #3 (P1/linhagens) e #45 (P2) compartilham contratos; um único responsável deve integrar a versão científica e revisar a PR #51 antes de adaptar linhagens.

## 3. Casos de desenvolvimento, sem novas aquisições

| Evento | Estado histórico observado | Estado sob D-001/D-002 |
| --- | --- | --- |
| **24340828**, Pantanal/2020 | 947 registros de fonte GlobFire, 57 datas; P1 legado com 978 feições, P2 legado com 57; pipeline antigo concluiu no ambiente local do usuário | **Não reprocessado integralmente nem validado**. Necessário conferir arquivos locais e regenerar produtos v2, sem substituição silenciosa. |
| **24194371**, 2020 | 18.175 registros de fonte, 128 datas; P1 legado com 30.795 feições. Aquisição anterior chegou a gerar produtos. `linhagens` falhou em 2020-09-10, **rank 97**, porque a soma das interseções superou a área do patch | **Bloqueado** até diagnóstico/correção justificada #44 e compatibilização científica v2. **Não** é um caso de validação independente. |

Números acima são **histórico documentado**, não garantia de que arquivos ainda existem no computador do usuário. O manifesto e os arquivos efetivos no disco local são a fonte para disponibilidade e integridade atual.

**Distinção científica:** os dados representam evolução de área QUEIMADA ACUMULADA, não movimento medido de uma frente de fogo. Crescimento geométrico de P2 pode incluir fusão/incorporação de área previamente queimada.

## 4. Pendências reais e bloqueios, na ordem de dependências

| Fila | Issue | Trabalho restante | Bloqueio / critério |
| --- | --- | --- | --- |
| P0 | [#44](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/44) | Executar diagnóstico #51 no P1 real, identificar origem da sobreposição/excesso, aprovar política de reparo sem apagar evidência | Acesso aos arquivos reais 24194371; D-013/D-014 |
| P0 | [#2](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/2) | Conferir aquisição, fontes locais, hashes e equivalência GEE/local; casos limítrofes | Evidência em dados reais; não baixar de novo sem necessidade |
| P0 | [#3](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/3) | Consolidar P1 por contato, auditoria intradata, rank/métricas, grafo/linhagens e testes reais | #44, D-002/D-013/D-014; aproveitar #52 |
| P0 | [#45](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/45) | Concluir/validar P2 retrospectivo, desempates, ausência de ancestrais, representatividade; integrar no fluxo | P1 final validado #3, D-001/D-003/D-004/D-007; aproveitar #52 |
| P1 | [#34](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/34) | Checkpoints reproduzíveis completos, invalidação por dependência, estado de subtarefas, desempenho/memória e arquivo de diagnóstico em falhas | #52 é apenas inspeção e progresso preliminar; não é solução completa |
| P1 | [#46](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/46) | Adequar validadores e `analises/regioes_moveis.py`, `incrementos.py`, `tr_igt.py`, `integracao.py`, `robustez.py`, API e atlas a P2 com menos datas; D-005–D-012 | Antes, diversos contratos exigem `set(datas_p1)==set(datas_p2)`. NÃO forçar o mesmo período |
| P1 | [#47](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/47) | Ampliar testes sintéticos, medir invariantes, regressão real e avaliação exploratória TR/IGT | Correção E2 não é validação científica E4 |
| P2 | [#31](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/31) | Homologação real da #49, merge após aprovação | IBGE/GEE real |
| P2 | [#40](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/40), [#43](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/43), [#42](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/42) | Paginação, navegação modular, rosáceas interativas | Evitar colisão com #49/#52 e terminologia antes de #46 |
| P2 | [#41](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/41), [#50](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/50) | README/documentação e polimento da landing existente | Landing deve ser atualizada com P2 v2 só após validade metodológica |
| P3 | [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48), [#4](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/4) | Estudo com novos incêndios, validação e distribuição | E2/E3/E4 antes da avaliação independente E5 |

## 5. Inventário dos arquivos de checkpoints e respectivos limites

**Na `main` (legado):**
- `execucoes/<ID>/dados/estudo_caso_<ID>/brutos_gee/`: arquivos originais quando a aquisição GEE foi realizada. Nem toda execução possui esse diretório.
- `execucoes/<ID>/dados/estudo_caso_<ID>/P1_componentes_<ID>.geojson` e `P2_regiao_movel_<ID>.geojson`: produtos locais, atualmente **legados**, que NÃO devem ser sobrescritos.
- `execucoes/<ID>/execucao.json`: manifesto de etapas legadas; `resultados/etapa1...etapa6/`: relatórios e derivados; `logs/`: logs por etapa. Testar SHA, assinatura do código, presença e integridade dos artefatos antes de afirmar que estão atuais.
- `execucoes/.burngeoflow/jobs.sqlite3` e `execucoes/.burngeoflow/logs/`: histórico de jobs e logs de execução. Histórico de job concluído não comprova validade sob D-001/D-002.

**Somente na PR #52, até merge:**
- `--preparar-metodologia-v2`: usa P1 local; **não invoca GEE** e **não executa o pipeline científico final**.
- `execucoes/<ID>/dados/estudo_caso_<ID>/derivados_v2/<versao>/`: P1/P2 experimentais separados; `manifesto_metodologia.json`, `estado_preprocessamento.json` e, se falhar, `diagnostico_bloqueio.json`.
- `GET /api/events/<ID>/pipeline-status` e o botão `Inspecionar arquivos` no painel: leitura sob demanda de brutos, hash, versão, faltantes, etapas legadas e erros. O progresso registrado por datas **não é barra de progresso de execução integral nem garante processo ativo**.
- O botão principal `Executar` **continua usando o pipeline legado**; mesmo após a PR #52, NÃO o anunciar como botão de reprocessamento v2.

**Na `main` após o merge da PR #51:**
- `resultados/etapa3/diagnostico_topologia_<ID>_<data>_<lado>_r<rank>.json`: evidência quando a soma de interseções viola o limite existente.

## 6. Definição explícita de “feito” e “não feito”

**FEITO e integrado na main:** componentes e testes das PRs #49/#51/#52/#53. **Ainda não integrado/homologado:** trabalho residual da branch `agente/integracao-e2`, tratamento numérico de D-013/D-014, processamento completo v2 dos dois IDs.

**FEITO na `main`:** API/atlas/landing inicial/catálogo ampliado #49/worker GEE batch/estágios científicos legados, cache/proveniência #53, diagnóstico de linhagens #51 e preparo v2 experimental/checkpoints/balanço D-005/STRtree #52.

**NÃO FEITO / NÃO COMPROVADO:**
- Aprovação da política numérica de tolerâncias e reparação em todos os casos;
- Diagnóstico real da origem topológica em 24194371 e correção;
- P1 conectado e P2 retrospectivo como **único fluxo oficial de ponta a ponta**;
- Suporte integral a P2 com menos datas em validação, TR/IGT, integração, robustez, API, gráficos e série;
- Recuperação seletiva completa, com dependências e backup dos derivados antigos;
- Reprocessamento científico integral dos IDs 24340828 e 24194371 sob a metodologia v2;
- Homologação visual/operacional da landing final e do catálogo ampliado com serviços externos;
- Validação científica independente por outros eventos/sensores; publicação/release final.

## 7. Retomada recomendada: ação exata, evitando retrabalho

1. Verificar issues e PRs vivos: #49/#51/#52/#53 já foram mescladas. Conferir `gh issue view 44`, `gh issue view 3`, `gh issue view 45`, `gh issue view 46`. NÃO abrir PR duplicada para componentes que já estão na main.
2. Usar o diagnóstico #51 **já presente na main** nos arquivos reais de 24194371, sem readquirir GEE; preservar SHA de entrada e registrar evidência real em #44.
3. Em paralelo, aproveitar o código da PR #52 **já na main** para compatibilizar TR/IGT, demais validadores e visualização com P2 de início próprio (#46); **não gerar indicadores finais pela v2 até compatibilizar a cadeia inteira**.
4. Homologar catálogo #49 **já na main** contra IBGE/GEE real quando houver ambiente, sem reimplementar nem iniciar aquisição completa de um ID para testar o catálogo.
5. Após revisão/homologação e autorização de merge, integrar PRs de modo sequencial; resolver colisões e repetir CI no HEAD integrado.
6. **Só depois:** reprocessar os dois IDs a partir dos insumos locais válidos, com backup/versionamento, checkpoints, relatórios e testes reais.

### Regras anti-retrabalho para todos os agentes

- **Antes de escrever código:** verificar esta tabela, a issue e PR associadas, SHA atual e proprietário do conjunto de arquivos em [COORDENACAO_AGENTES.md](COORDENACAO_AGENTES.md).
- **Uma tarefa, um dono de integração.** Não abrir PR paralela duplicada sobre trabalho em curso. Agentes auxiliares fornecem testes, análise ou commits para o dono.
- Separar no relatório: `Implementado na branch`, `CI aprovado`, `Integrado na main`, `Homologado em dados reais`, `Validado cientificamente`. Esses estados NÃO são equivalentes.
- Nunca falsificar testes concluídos, status de tarefas do GEE ou existência de dados locais.
- Atualizar este documento **apenas em marcos** (merge, erro real diagnosticado, mudança de escopo/estado), conciliando com GitHub, e evitar commits de status a cada execução de CI.
