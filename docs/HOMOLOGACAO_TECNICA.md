# Homologação técnica do BurnGeoFlow

21/12/2026 · `patches-retro-1` e `indicadores-retro-3` · **12 de 12 itens técnicos conferidos no lote disponível**.

A unidade de verificação é a execução local sobre dados adquiridos e preservados. O lote contém oito incêndios, incluindo os dois casos de uma data. Usamos os oito nas verificações aplicáveis e reservamos outros IDs para o piloto. A validação em dados independentes e a distribuição científica continuam em aberto.

| Item do checklist | Resultado e evidência |
|---|---|
| 1. P1 acumulado | A [reprodução das entradas](HOMOLOGACAO_RETOMADA.md) conferiu 34.748 feições e a separação em 8.906 componentes por data. O agrupamento é transitivo por contato de borda ou vértice. |
| 2. P2 retrospectivo | [Seleção e calendário](HOMOLOGACAO_RETOMADA.md) verificados a partir do maior componente final. O 24194371 começa com três observações sem ancestral P2. |
| 3. Fusões e ancestralidade | [Grafo temporal](AUDITORIA_EXECUCOES_2026-12-20.md) e 8.855 vínculos conferidos. O [diagnóstico do rank 97](DIAGNOSTICO_TOPOLOGIA_LINHAGENS.md) identificou cerca de 1,19 m² de dupla contagem no cálculo antigo. |
| 4. Fórmulas dos indicadores | [141.457 conferências de campos](VALIDACAO_MATEMATICA_INDICADORES_2026-12-20.md) sem divergências pelo critério aritmético documentado. As bibliotecas geométricas são compartilhadas. [Convenções de direção e unidades](CONFRONTO_IGT_E_BIC.md) explicitadas. |
| 5. Geometrias controladas | [Área, fusão e lacuna](../tests/test_auditar_formulas_retro.py), [ganho, perda e translação](../tests/test_modelo_erro_e_igt.py), [contatos e calendários](../tests/test_exportar_patches.py) e [retomada](../tests/test_homologacao_retro.py) cobertos por testes. |
| 6. Sete incêndios solicitados | O lote efetivamente fornecido continha [oito IDs](HOMOLOGACAO_RETOMADA.md). Os oito passaram nos testes aplicáveis desde os brutos e geraram ZIP com CRC válido. |
| 7. Uma data | 24777162 e 24777166 mantiveram cinco descritores espaciais cada e nenhuma transição ou direção artificial. |
| 8. Reprodutibilidade | [Reexecução e interrupção controlada](HOMOLOGACAO_RETOMADA.md) reproduziram os indicadores. Entre ambientes, coordenadas e ranks coincidiram. O maior desvio de área foi de aproximadamente 0,00012 m². |
| 9. Painel | [Teste em Chromium](../scripts/smoke_browser.py) cobre catálogo, fila e Atlas com respostas de API simuladas. Os [testes da API](../backend/tests/test_atlas_patches.py) verificam o fluxo retrospectivo. A [apresentação](LANDING_SCROLLYTELLING.md) usa os 57 quadros do 24340828. |
| 10. Independência do legado | [A CLI de patches](../tests/test_exportar_patches.py) calcula P2 e os indicadores sem o rastreamento histórico. A [instalação compacta](../scripts/verificar_instalador_windows.py) funciona sem a árvore do visualizador legado. |
| 11. Documentação | [Método](METODOLOGIA.md), [proveniência](PROVENIENCIA.md), [instalação](../README.md), [avaliação exploratória](AVALIACAO_TR_IGT_E4.md) e [piloto](CATALOGO_E_PILOTO.md) separam as etapas e seus limites. |
| 12. Issues resolvidas | Encerramentos conferidos no GitHub após integração. Sete das dez issues abertas na revisão foram concluídas. As outras três exigem evidências adicionais. |

## Resultado da revisão do GitHub

Foram encerradas [#2](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/2), [#34](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/34), [#44](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/44), [#45](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/45), [#46](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/46), [#47](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/47) e [#50](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/50). A [execução do CI da revisão científica](https://github.com/DomingosThiagoCode/BurnGeoFlow/actions/runs/50786373696) concluiu regressão, API, frontend e instalação limpa no Windows.

| Pendência | Evidência necessária |
|---|---|
| [#31](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/31) | Consultas autenticadas ao GEE para MS, Brasil e polígono desenhado e conferência do cache. O catálogo histórico do Pantanal já foi relido offline. |
| [#48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48) | Executar o [piloto](CATALOGO_E_PILOTO.md) e avaliar eventos inéditos segundo protocolo confirmatório congelado. Nenhum dos oito casos de desenvolvimento conta como validação independente. |
| [#4](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/4) | Verificar a operação autenticada, concluir a avaliação científica em outros eventos e confirmar direitos e licença antes da distribuição. |

## Limites da interpretação

Dos 273 intervalos P2, cinco não tiveram ganho e 268 permitiram a comparação direcional. A [avaliação exploratória](AVALIACAO_TR_IGT_E4.md) encontrou intervalos nos quais o centroide e o conjunto dos incrementos apontam para direções muito diferentes. As [datas das quebras pelo BIC](CONFRONTO_IGT_E_BIC.md) variaram com as hipóteses em quatro séries e faltou cobertura nas outras quatro. Não foram adotadas fases oficiais. O estudo descreve a evolução geométrica da área queimada observada pelo GlobFire. Permanece sem aferição da frente de fogo no terreno.
