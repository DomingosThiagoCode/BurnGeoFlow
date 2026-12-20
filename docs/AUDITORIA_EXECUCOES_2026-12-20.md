# Homologação técnica offline — execuções de 20/12/2026

Base auditada: main `ac19123ba03927a3e9c4faffb8b1f5fb320fc9b8`. Esta entrega propõe a versão de derivados `indicadores-retro-2` sobre `patches-retro-1`. Não representa homologação externa, nem nova aquisição GEE, nem integração na main.

## Evidências

O pacote de execuções fornecido pelo pesquisador (14 volumes) continha 1.209 arquivos regulares; a reconstrução verificou os CRCs e tamanhos. Oito IDs distintos e nove publicações (duas de 24340828 com os mesmos hashes dos produtos). SHA-256 dos P1/P2 publicados e do P1 normalizado de origem conferidos com os manifestos; a série foi conferida com o hash do manifesto ou, para os dois manifestos antigos de data única, com o conteúdo do ZIP publicado. Não incluir geometrias ou dados brutos no Git.

| ID | Datas P1 | Datas P2 | Componentes-data | Transições P1/P2 | Reparos após projeção | Resultado do cálculo |
|---|---:|---:|---:|---:|---:|---|
| 24194371 | 128 | 125 | 7569 | 127/124 | 269 | Concluído |
| 24194951 | 35 | 35 | 560 | 34/34 | 26 | Concluído |
| 24340828 | 57 | 57 | 314 | 56/56 | 51 | Concluído |
| 24478568 | 38 | 38 | 328 | 37/37 | 21 | Concluído |
| 24612885 | 8 | 8 | 41 | 7/7 | 0 | Concluído |
| 24613294 | 16 | 16 | 92 | 15/15 | 0 | Concluído |
| 24777162 | 1 | 1 | 1 | 0/0 | 0 | Concluído, temporal não aplicável |
| 24777166 | 1 | 1 | 1 | 0/0 | 0 | Concluído, temporal não aplicável |

Em auditoria independente das operações do exportador, embora utilizando a mesma integral de área WGS84, todas as datas do P1 mantiveram a cobertura do P1 normalizado de origem (máxima diferença de área simétrica 1,90e-9 m²). Não foram encontrados contatos entre componentes P1 publicados distintos, ranks fora da ordem, divergências entre P2 e P1, nem seleção retrospectiva diferente do maior escore de interseção positiva. Não ocorreram empates de escore máximo exato no conjunto. Isso avalia a origem local normalizada, não a detecção de queimadas pelo satélite ou a completude da consulta GEE.

O balanço espacial D-005 foi recalculado por diferenças/interseções com a união anterior de P1. Para 24194371: 9.752,163729 km² novos, 8.031,666905 km² incorporados, 0,002764 km² perdidos, considerando todas as transições P2 observadas. Para 24340828: 814,429232 km² novos, 163,440700 km² incorporados, 0,000184 km² perdidos. Não confundir perda geométrica com desqueima ou soma de fluxos com área de união final. Máximos resíduos de partição e fechamento em 24194371: 0,051333 e 0,061767 m²; diferença máxima versus CSV: 0,051810 m². Em 24340828: 0,00001683 e 0,00001614 m²; diferença versus CSV: 0,00001683 m². Resíduos reportados sem instituir limiares científicos.

## Diagnóstico e correção

- #44, caso histórico 10/09–11/09/2020: no P1 normalizado anterior à publicação, o rank 97 (855.479,912266 m²) intersecta o rank 3 em 1,190234 m² e o rank 83 em 855.479,912266 m². A soma excede a união das interseções em 1,190234 m². A publicação atual agrupa componentes por contato de origem, eliminando essa duplicação entre componentes publicados. Isso não identifica em qual etapa remota surgiu a sobreposição nem calibra reparos da reprojeção.
- Falha atual de indicadores (distinta de #44): na transição 11/11–12/11/2020, a interseção plana calculada era 17.753.433.478,192905 m², maior que a área do polígono menor (17.753.433.478,192844 m²) em 0,00006103515625 m². A contenção era verdadeira pelo predicado topológico; a diferença menor\maior estava vazia e a interseção era topologicamente igual ao menor. Outras duas transições também excediam o limiar anterior. Trata-se de arredondamento da medida, não de geometria impossível. Pela identidade de conjuntos, interseção e união são respectivamente as áreas do menor e do maior quando a contenção está comprovada. Nenhuma coordenada ou tolerância foi alterada. Resíduos originais e método são registrados; falhas sem contenção que excedam o limiar preexistente continuam interrompendo a análise.
- A análise completa de 24194371 terminou em aproximadamente 309 s nesta máquina (pico RSS de 697.408 KiB, cerca de 681 MiB), com 127 transições de P1, 124 de P2 e 620 registros de segmentação. Tempo não constitui benchmark comparativo nem garantia para Windows.
- Cache de indicadores versionado e preservado: `indicadores-retro-2` não reutiliza silenciosamente os resultados de `indicadores-retro-1`. Não se alteram P1/P2/ZIPs já publicados.

## Repetição

A partir da raiz, com as dependências do projeto:

```bash
python -m scripts.auditar_patches_publicados CAMINHO_PUBLICACAO CAMINHO_P1_NORMALIZADO > auditoria.json
python -m unittest discover -s tests -p 'test_analisar_regiao_movel.py'
python -m unittest discover -s tests -p 'test_auditar_patches_publicados.py'
python -m unittest discover -s backend/tests
```

O relatório JSON registra os hashes, violações categóricas, empates, resíduos e totais. A ausência de violações categóricas não autoriza ignorar os resíduos, nem substitui avaliação independente da referência científica. Para recalcular indicadores, usar a versão atualizada do Atlas sobre as publicações existentes; não exige nova aquisição GEE.

Ambiente local de auditoria: Python 3.12, Shapely 2.2, pyproj 3.8, ijson 3.6. Núcleo: 224 casos, 216 aprovados, 6 pulados e 2 erros por falta do arquivo histórico `dados/estudo_caso_24340828/P1_componentes_24340828.geojson`; esses erros também ocorrem na base sem a correção. Não substituir a referência antiga por produtos atuais nem desativar testes. Backend: 46 aprovados. Os casos sintéticos direcionados novos passaram; não significa cobertura de todo o protocolo D-015.

## Checklist de homologação (5/12, escopo técnico offline)

| Item | Estado | Evidência ou condição restante |
|---|---|---|
| P1 representa os componentes acumulados | Aprovado local | Cobertura, ranks e disjunção comparados com a origem local de oito IDs. |
| P2 retrospectivo do maior final | Aprovado local | Rank final 1, ancestralidade por maior interseção positiva conferida em oito IDs. |
| Fusões e ancestralidades corretas | Parcial | D-005 e escolhas P2 auditados; validar toda a classificação de linhagens após reprojeção e reparos, D-013/014. |
| Indicadores correspondem às fórmulas documentadas | Parcial | Identidade de contenção, principais áreas e balanço aferidos; revisão completa TR/IGT, forma relativa, sensibilidade e segmentação BIC segue em aberto. |
| Testes sintéticos produzem resultados esperados | Aprovado no escopo executado | Contenção, sobreposição parcial, fusão e proveniência; demais casos do protocolo ainda a expandir. |
| Sete incêndios passam pelos testes aplicáveis | Aprovado local, oito em vez de sete | Oito cálculos completos e auditorias geométricas, sem aquisição nova/E5. |
| Data única | Aprovado local | Ambos os IDs com uma observação: nenhuma transição, TR ou segmento temporal. |
| Reprodutibilidade | Parcial | Hashes, script e ambiente identificados; repetição integral e paridade GEE/Windows pendentes. |
| Painel apresenta metodologia atual | Parcial | Testes do backend e cache aprovados; build/smoke do frontend e operação real precisam ser confirmados no SHA integrado. |
| Sem dependências indevidas do legado | Parcial | Análise atual opera sobre P1/P2 retrospectivos sem executar rastreamento anterior; dois testes ainda requerem arquivos históricos, e a auditoria integral de dependências segue necessária. |
| Documentação atualizada | Parcial | Evidências e versão do cache documentadas nesta revisão; alinhar critérios científicos e integração. |
| Issues resolvidos encerrados | Pendente | Não encerrar #2/#3/#44/#45/#46/#47 sem todos os critérios e integração; demais issues permanecem conforme escopo. |

Não é 12/12 nem validação externa. A amostra atual basta para a primeira auditoria; ampliar para dezenas de eventos depois de estabilizar critérios e ambiente.
