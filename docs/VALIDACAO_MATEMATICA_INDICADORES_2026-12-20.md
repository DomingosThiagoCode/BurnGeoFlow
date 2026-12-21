# Homologação matemática offline dos indicadores retrospectivos

**Registro histórico da auditoria.** Em 21/12/2026, consultar a [homologação consolidada](HOMOLOGACAO_TECNICA.md) para a situação das issues e o [confronto com o artigo completo](CONFRONTO_IGT_E_BIC.md) para a conferência posterior da Figura 3.

Base integrada: `f7bedb06f7c6086a97029a614eb37595021750ae` (PR #65).
Produtos: `patches-retro-1` e `indicadores-retro-3`.
A auditoria não modifica cálculo, cache, P1/P2, ZIP, API ou parâmetros
científicos. Nenhuma readquisição do GEE.

## Método e escopo

`scripts/auditar_formulas_retro.py` lê uma publicação e o JSON de indicadores.
Não importa nem executa o código de cálculo de paisagem, TR ou IGT.
Reprojeta cada componente P1 e verifica área, perímetro e forma; reconstrói
as posições P2, extremos, centroide, deslocamentos e diferenças espaciais.
Calcula TR/IGT e agregações por álgebra independente. Usa as mesmas bibliotecas
GEOS/PROJ e a política de reparo LAEA vigente: não é independência de
implementação geométrica, de sensor ou de aquisição.
As identidades de interseção/união são derivadas de ganho e perda, em vez
de repetir o ramo de tratamento de contenção do código de produção.

| Família | Contrato confrontado |
|---|---|
| P1/P2 forma | S = P/(2√(πA)), A em km², P em km; média ponderada pela área LAEA. |
| Paisagem | Dominância do maior e representatividade P2, densidade por km², área secundária, divisão 1−Σ(Aᵢ/A)²; área WGS84 declarada pelo P1 usada no cálculo de paisagem. |
| Descritores TR | Centroide de área LAEA; extremos do contorno exterior WGS84 (desempate por distância ortogonal); Δx, Δy, distância e azimute geodésicos WGS84, taxa por dias decorridos. |
| Polígono TR | Ganho G = área(R₁∖R₀), perda L = área(R₀∖R₁), incremento líquido A₁−A₀, I = A₀−L, U = A₀+G, J = I/U, retenção 100I/A₀; avanço e amplitude a partir da caixa LAEA. |
| Razões TR | Extensão absoluta N/S e L/O dos deslocamentos de extremos, razões com sinal por extensão, assimetria, A₁/A₀, variação 100(A₁/A₀−1), S₁/S₀; divisão por zero produz nulo. |
| IGT | Partes poligonais de ganho/perda, áreas, frações, centroide, azimute ganho a partir do centroide anterior, perda em direção a ele, soma vetorial ponderada pela área, concentração, diferença angular e fechamento G−L = A₁−A₀. |
| Linhagens | Classificação por graus dos vínculos positivos exportados, já conferidos espacialmente por auditoria anterior. |
| Calendário | Somente observações reais; cinco descritores por posição; nenhuma transição artificial em data única ou antes do início P2. |

Conferência das fórmulas conforme [protocolo TR/IGT](PROTOCOLO_TESTES_TR_IGT.md)
e dissertação Oliveira (2024), pp. 34, 39–41 e 45, já revisada na #63.
Razões usam a convenção explícita atual/anterior.
O artigo original IGT de Barbosa e Oliveira (2022), pp. 299–304, não foi
integralmente recuperado: o confronto IGT verifica a formulação documentada
no projeto, sem afirmar equivalência integral à publicação externa.
A análise D-005 por área integral WGS84 consta na
[auditoria anterior](AUDITORIA_EXECUCOES_2026-12-20.md).
A segmentação BIC continua **exploratória** e não é parte dos indicadores
homologados nesta auditoria (ver [comparação BIC](AVALIACAO_EXPLORATORIA_BIC_2026-12-20.md)).

O comparador usa tolerância relativa e absoluta de 1e-9 nas unidades do
campo, ou diferença circular absoluta de 1e-9 grau nos azimutes. É apenas
critério de comparação aritmética entre implementações no mesmo ambiente,
não tolerância topológica, de sensor ou de aceitação científica. Valores
indefinidos devem coincidir como nulos e chaves não podem faltar nem repetir.
Mantém as regras operacionais vigentes, inclusive limiar de concentração de
1% e de coincidência geodésica de 1e-6 m; não as promove a decisões científicas.

## Resultado nos oito incêndios

| ID | Verificações de campos | Divergências |
|---|---:|---:|
| 24194371 | 104481 | 0 |
| 24194951 | 9039 | 0 |
| 24340828 | 13170 | 0 |
| 24478568 | 10056 | 0 |
| 24612885 | 1568 | 0 |
| 24613294 | 3037 | 0 |
| 24777162 | 53 | 0 |
| 24777166 | 53 | 0 |
| **Total** | **141457** | **0** |

Contagem de comparações de campos, não de testes unitários independentes,
nem de observações estatisticamente independentes. Foram 8.906 patches,
284 datas P1, 281 posições P2, 1.405 descritores, 1.365 segmentos e 273
transições TR/IGT. Os dois casos de uma data não têm transições.

Exemplos de máximos de diferenças absolutas medidos (nas respectivas unidades):

| Campo | Diferença máxima |
|---|---:|
| Área LAEA do patch (km²) | 0 |
| Perímetro LAEA do patch (km) | 0 |
| Índice de forma | 1,43e-14 |
| Média ponderada da forma | 1,43e-14 |
| Divisão da paisagem | 0 |
| Posição x do descritor (m) | 0 |
| Distância geodésica (km) | 0 |
| Jaccard | 8,11e-15 |
| Retenção (pontos percentuais) | 6,26e-13 |
| Concentração IGT | 1,00e-15 |
| Azimute médio ponderado (graus) | 5,69e-14 |
| Fechamento de área IGT, G−L versus A₁−A₀ (km²) | 9,79e-11 |

O ambiente é o mesmo da auditoria v3: Python 3.12.16, Shapely 2.2.0,
GEOS 3.14.1, pyproj 3.8.0, PROJ 9.8.1. Os JSONs offline foram gerados
diretamente pelo cálculo v3 e não pela escrita de cache; por isso não
contêm a assinatura de cache. O verificador confere os hashes de P1/P2
contra o manifesto, reporta hash da série, indica se o JSON está assinado
e não atribui assinatura inexistente. A tabela a seguir identifica
os bytes dos JSONs offline efetivamente confrontados.

| ID | SHA-256 do JSON |
|---|---|
| 24194371 | `5a4b775ca036434b936701c99c32e70b6d311505545ca44a36c344abb875637b` |
| 24194951 | `ddc4ba80508f4d3fba3e252506546ea94f2cf8cab4f77aa64e1b5fcbea7cd878` |
| 24340828 | `6430b46a52ee6fe1c3bff978548d971a6faa4a1f864bd2f5109283f5fe8e5e5a` |
| 24478568 | `ce86237b74500d4a43f21fbfb9129c713e323521e397f3babf44dd1384f3ec4f` |
| 24612885 | `89fcd3a77b285d3e1f549c6f6fb122ef82213fb72ab1630139ada76cba612b58` |
| 24613294 | `ae8c99bb04cf178338a18bdcb24da69db9f4db6322164dbc69a1d3fd50e1dd66` |
| 24777162 | `91c357641e8376e30927e709afd2ad882f048d580d17f624b8358d6920359477` |
| 24777166 | `4bf7042799c8553f2a2550efbb4334928dd6a4585246ec82bff2db6d6e4f1cf0` |

## Repetir

A partir da raiz do repositório, use a publicação que contém o manifesto,
P1, P2 e série originais. Aponte para o JSON v3 calculado por ela:

```bash
python -m scripts.auditar_formulas_retro PUBLICACAO PUBLICACAO/indicadores-retro-3/indicadores.json > auditoria_formulas.json
python -m unittest discover -s tests -p test_auditar_formulas_retro.py
```

A auditoria não dispara aquisição, nem reconstrói o cache. Se a v3 ainda
não estiver calculada, abra o ID no Atlas atualizado para gerar os
indicadores localmente; não execute uma nova aquisição por esse motivo.
Resultados de máquinas diferentes podem ter resíduos diferentes; o relatório
indica divergências, exemplos e máximos por campo e retorna código não zero
em caso de falha.

Novos testes sintéticos: fusão, intervalo de dois dias, estabilidade,
deteção de alterações em quatro famílias de indicadores, data única,
rejeição de fonte adulterada e recuperação de uma interrupção simulada na
gravação de derivados (falha após gerar o JSON temporário, nenhuma pasta
parcial publicada, repetição byte a byte, reuso sem recálculo, arquivos
de origem imutáveis). Isso comprova recuperação por etapa local, não
redução de memória nem recuperação interna por data após queda do processo.

## Conclusão e limites

As fórmulas documentadas dos indicadores publicados estão verificadas
tecnicamente nos oito casos, inclusive 24194371 e 24340828. Não se
alteraram definições nem parâmetros para obter concordância.
O critério matemático do checklist técnico pode ser concluído;
não equivale à homologação científica integral de TR/IGT, BIC ou E5.
Continuam abertas: equivalência autenticada GEE/local (#2, #31, #45),
política quantitativa de reparos e resíduos/desempates (#44, #45), seleção
e sensibilidade de indicadores/limiares e BIC (#46, #47), escalabilidade
e retomada granular em ambiente real (#34), validação independente de
novos incêndios (#48), acabamento visual (#50) e distribuição (#4).
