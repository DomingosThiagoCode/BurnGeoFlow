# Protocolo para validação em novos eventos

Preparação do teste da [issue #48](https://github.com/DomingosThiagoCode/BurnGeoFlow/issues/48).
Após E2, E3 e E4, a preparação foi autorizada para todos os 16 IDs elegíveis, em quatro lotes, comparando por incêndio o erro com e sem movimento e forma. A especificação foi registrada no [PR #76](https://github.com/DomingosThiagoCode/BurnGeoFlow/pull/76) antes da listagem dos IDs. O início das aquisições continua separado desta preparação. [Roteiro](ROTEIRO.md) · [D-010 a D-016](METODOLOGIA.md#d-010--avaliação-exploratória-da-aplicabilidade-dos-indicadores-trigt)

## Situação em 21/12/2026

[Três rodadas do piloto](RESULTADOS_PILOTO.md) concluídas com os 12 candidatos do [manifesto original](candidatos_e5.json). O desenho dos estratos foi preservado. Os resultados do piloto são exploratórios. As regras abaixo delimitam o teste proposto para dados ainda não examinados.

## Proposta de confirmação interna para séries longas

**Pergunta primária.** Ao reconstruir a concentração das direções de ganho, adicionar a taxa de deslocamento do centroide e a mudança do índice de forma reduz o erro absoluto médio em relação aos indicadores de P1 mais a representatividade do P2?

**Universo.** Usar o mesmo catálogo do Pantanal de 2020. Excluir os oito IDs de desenvolvimento e todos os 12 do piloto, inclusive os casos sem pares. Restam 2.448 IDs. O protocolo por blocos exige no mínimo 24 concentrações definidas, portanto no mínimo 25 posições. Há 16 eventos restantes com 25 ou mais datas no recorte, dez entre 25 e 30 e seis com 31 ou mais. A proposta abrange os 16, sem seleção de acordo com as respostas. Eles têm 5.556 registros no recorte. Múltiplos registros podem referir-se à mesma data. A duração no recorte não garante 24 concentrações válidas no P2. O alvo é esse subconjunto do catálogo, sem extrapolação para incêndios curtos ou outros anos. Essa escolha privilegia a comparação por blocos em relação a uma segunda amostra equilibrada de durações. A cobertura espacial e os casos curtos já foram descritos no piloto.

**Inclusão, falhas e custos.** Dividir em quatro lotes fixos de até quatro casos. Congelar candidatos, código e regra antes de consultar resultados dos novos eventos. Uma falha operacional suspende a aquisição, preserva o estado e exige revisão antes de retomar. Não substituir ou reordenar IDs. Manter os 16 no denominador da cobertura e reportar em separado ausências por falha, falta de ancestral ou ganho vazio. Uma concentração definida pode ter direção média indefinida. O critério do teste é a disponibilidade da concentração. Para as descrições espaciais registrar área final, forma final, máximo de componentes, convergências, duração efetiva, reparos e menor representatividade. Esses atributos são descritivos e não reclassificam a amostra.

**Cálculo fixado na proposta.** Repetir o [procedimento de E4](AVALIACAO_TR_IGT_E4.md) sem ajustar a penalidade ou escolher regressores segundo o resultado. Usar regressão ridge com penalidade unitária, sem penalizar o intercepto, padronização apenas no treino e quatro blocos cronológicos. Avaliar os dois últimos com o histórico anterior e excluir a última observação de treino a cada divisão. Os preditores e a concentração referem-se ao mesmo intervalo. P2 depende do último dia. A pergunta é de reconstrução contemporânea e não de previsão.

**Desfecho.** Para cada ID elegível calcular EAM ampliado menos EAM de P1 com representatividade. O EAM é a média dos resíduos absolutos das observações de teste do ID. O efeito primário é a mediana dessas diferenças, com um voto por incêndio. Valores negativos indicam menor erro. A mediana reduz a influência desproporcional de um único caso observada no piloto. Mostrar os resultados individuais, a média, o número de melhoras, empates e pioras e a faixa das medianas ao retirar um ID por vez. A faixa é um diagnóstico de influência, sem interpretação de intervalo de confiança. Comparações com P1 isolado e média de treino são secundárias e não substituem a referência primária.

**Interpretação.** Registrar vantagem descritiva consistente somente se a mediana for negativa e continuar negativa em todas as exclusões individuais. Aplicar a regra simétrica para piora. Se faltar comparação após uma exclusão, houver empate da mediana ou o sinal variar, classificar o resultado como inconclusivo. Mostrar a cobertura, incluindo não elegíveis. Não emitir conclusão definitiva com lotes pendentes ou falhas sem investigação. O critério é de direção e estabilidade do efeito, sem limiar arbitrário de importância física ou inferência populacional. Datas, concentração, área incorporada, expansão, diferenças angulares e cenários BIC continuam auxiliares. Toda alteração após observar respostas exige uma nova versão e outros casos.

## Como preparar e executar a confirmação

**Situação em 21/12/2026.** A [amostra registrada](amostra_confirmacao_e5.json) usa somente metadados. A seleção foi reproduzida com o catálogo original. Os quatro lotes foram ensaiados offline com geometrias sintéticas e respostas simuladas do Earth Engine. Não houve aquisição dos 16 casos nesta preparação. Nenhum resultado do piloto entra no cálculo confirmatório.

### Lista registrada e diagnóstico offline

| Lote | IDs na ordem de processamento | Datas por ID, somadas | Registros no recorte |
|---|---|---:|---:|
| 1 | 24478532, 24194735, 23767802, 24194348 | 104 | 1.064 |
| 2 | 23872356, 24477538, 24194973, 23872348 | 142 | 1.447 |
| 3 | 23662682, 24340779, 24478420, 24194892 | 127 | 1.653 |
| 4 | 24194679, 24340873, 24194761, 24194399 | 128 | 1.392 |
| **Total** | **16 eventos** | **501** | **5.556** |

Dos 2.468 IDs do catálogo, excluímos oito de desenvolvimento, 12 do piloto e 2.432 dos restantes com menos de 25 datas. O SHA-256 do JSON canônico da seleção é `ed0270fe82bf16f62dc11a4ec9afcad752957ed184b30d66608d5381a140a904`. A serialização usa `json.dumps(dados, sort_keys=True, allow_nan=False).encode()` em Python. As 501 datas contam cada série separadamente. A verificação da disponibilidade de P2 e das concentrações depende dos polígonos.

Na raiz do projeto atualizado, use o mesmo ambiente do piloto e preserve a pasta `execucoes`. Este comando confere a lista registrada e imprime os quatro lotes sem acessar o Earth Engine.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5 --diagnostico
```

Se o catálogo original estiver em `execucoes/catalogo_globfire`, a ferramenta também reproduz a seleção usando o arquivo do Pantanal de 2020 com nome iniciado por `46379f1084`. Em outro local, indique `--catalogo CAMINHO_DO_JSON`. Na ausência da cópia local, utiliza o plano registrado e avisa no diagnóstico. Um catálogo divergente interrompe a execução. No Linux com o ambiente ativo, substitua o caminho do executável por `python`.

### Registro anterior a qualquer nova aquisição

Antes de iniciar o teste, reveja as regras acima e registre o ambiente em que os dados serão obtidos. Execute uma única vez o comando de congelamento. Ele funciona offline.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5 --congelar
```

Os 16 casos entram em ordem crescente do SHA-256 do texto UTF-8 `pantanal-2020-confirmacao-1/2020/ID`, com o ID em decimal. O programa rejeita a sobreposição com os oito casos de desenvolvimento e os 12 do piloto. Se existir uma pasta de patches anterior para algum candidato, interrompe para investigar a independência. Não apague os dados para contornar esse aviso.

Preserve `execucoes/confirmacao_e5/manifesto.json` e registre o SHA-256 exibido antes do primeiro lote. O manifesto fixa candidatos, ordem, código, protocolo, versões e dependências. O relatório acumulado incorpora essa mesma declaração. A conferência de integridade não comprova a data do compromisso por si só. Registre o hash com data no caderno de pesquisa ou na issue antes de iniciar as aquisições.

### Um lote por vez

Use o projeto GEE e o OAuth da instalação do piloto. A opção `--consultar` autoriza o uso da quota do projeto para até quatro IDs do lote indicado. Os casos longos podem exigir permissão para ativos temporários. Não há estimativa confiável de duração a partir do número de registros do catálogo.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5 --lote 1 --consultar
```

Confira o relatório e os custos de cada lote. Se não houver pendências, troque o número para 2, depois 3 e finalmente 4. Cada chamada termina no lote indicado. Sem `--consultar`, o processamento exige insumos locais. O controle de execução é compartilhado com o piloto. Uma nova chamada para lote completo confere as publicações e retorna sem repetir a aquisição.

Se houver interrupção, mantenha os dados e verifique o terminal, o campo `interrupcao`, os diagnósticos, a quota e as tarefas do Earth Engine. Depois de investigar, repita o comando do mesmo lote com `--retomar`. A tentativa anterior fica em `historico`. Um arquivo alterado, uma falha científica ou uma mudança de versão exige revisão. Não mude o código ou as dependências durante a série.

### Um arquivo para a revisão

Para a conferência remota, basta o arquivo **`execucoes/confirmacao_e5/confirmacao.json`** da última etapa. Preserve localmente os ZIPs, os insumos de aquisição, as páginas e os diagnósticos. Não envie o arquivo de ambiente, tokens nem o diretório de credenciais.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5 --conferir execucoes/confirmacao_e5/confirmacao.json
```

O verificador portátil confere o código e a amostra registrada. Reproduz a seleção quando o catálogo original está disponível e recalcula a cobertura, os tamanhos dos blocos e os resumos a partir dos resultados disponíveis. A reprodução dos perímetros e das fórmulas ocorre na máquina de origem. O relatório separa nova área e área previamente queimada nos intervalos P2, sem atribuir zero a um evento sem par. O resumo mantém a conclusão pendente até completar os quatro lotes. Uma classificação descritiva exige ainda revisão dos casos, ausências, reparos e limitações antes da redação científica.

## Seleção e congelamento

1. Registrar universo de seleção com versão GlobFire, coleções, regiões,
   período, data da consulta e filtros do catálogo. Deduplicar por
   identidade do evento e verificar vínculos quando a busca cruzar anos.
2. Reservar 24340828 e 24194371 para desenvolvimento, junto com qualquer
   outro evento utilizado para diagnóstico ou escolha de parâmetros.
   Registrar os IDs excluídos por esse motivo antes do sorteio.
3. Incluir candidatos com ID verificável e registros GlobFire rastreáveis
   dentro do universo definido. Registrar motivos de exclusão por candidato.
   Descrever dimensões, duração, forma, fragmentação e frequência de fusões
   usando fontes ou descritores P1 definidos previamente. Para características
   ausentes no catálogo, registrar a etapa em que serão medidas. Manter no
   inventário os candidatos com descritores ausentes e explicitar como
   participam da seleção. Preservar eventos de representatividade P2 baixa.
4. Congelar amostra inicial pequena, regra de ampliação, tamanho e composição,
   critérios e ordenação por estrato, semente se aplicável, regras de
   substituição e limites operacionais. Registrar lacunas de cobertura.
   Incluir manifesto com SHA de código, versões metodológica e de esquema,
   parâmetros e dependências. Separar o congelamento do acesso aos resultados
   TR/IGT confirmatórios. Uma alteração metodológica após análise dos
   resultados exige nova versão e uma amostra confirmatória independente.

## Execução e evidências

Para cada evento, registrar coleção e ano, ID, insumos e SHA-256,
contagens e datas efetivamente observadas em P1 e P2, representatividade,
estado de cada etapa, reparos, invariantes geométricos, logs, hashes de
saída, tempo, pico de memória e custo de aquisição. Usar a referência P1
para segmentação e aplicar os procedimentos congelados em E4 para
interpretabilidade, redundância, sensibilidade, robustez e diferenciação.
Registrar separadamente área nova e incorporação, e aplicar os controles
de escala, duração e representatividade definidos em E4.

Registrar ausências por etapa e causa, incluindo falha de aquisição,
bloqueio topológico, ausência de ancestral, denominador inválido e
indicador inaplicável. Manter os casos selecionados no denominador de
cobertura, com os motivos de execução incompleta. Calcular cada medida
com o denominador e as condições de aplicabilidade previstos no protocolo.
Ampliar conforme os limites e critérios congelados, com custos e falhas
acumulados registrados por rodada.

## Relatório

Publicar universo, fluxo de seleção, proporção de eventos processados,
resultados por estrato, condições de aplicabilidade e resultados negativos.
Identificar onde os dados sustentam aplicação parcial ou inaplicabilidade
de um indicador, com incerteza e limites de reprodutibilidade. Esta fase
avalia aplicabilidade interna ao GlobFire. Aferição com outros sensores
e alegações sobre propagação física requerem estudo separado.

A preparação dos 16 casos não permite concluir o teste. É necessário processar os novos eventos e revisar os resultados. O piloto não será reclassificado retrospectivamente.

### Registro histórico de 20/12/2026

O [piloto operacional](CATALOGO_E_PILOTO.md) já tem universo verificado,
12 candidatos, três rodadas e limites de execução. Os candidatos foram
definidos só com metadados. Naquela data o estudo confirmatório e o processamento
dos novos eventos ainda estavam pendentes.
