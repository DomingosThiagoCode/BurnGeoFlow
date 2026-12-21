# Verificação geográfica e preparação da amostra E5

## Catálogo

Na malha [BR_UF_2024.zip](https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/malhas_municipais/municipio_2024/Brasil/BR_UF_2024.zip)
baixada do IBGE em 20/12/2026, SHA-256
`be61a1e11bf86b265098b5a0b02eb836237421ad73354b1f0892fb6be4598866`,
tanto MS como a união Brasil geraram limites válidos. A geometria do
país tem 1.003 partes e 15.288.539 bytes em GeoJSON compacto. Sozinha
já excede os [10 MB por solicitação](https://developers.google.com/earth-engine/guides/usage#request-payload-size)
do Earth Engine.

Acima de 3.000.000 bytes, o catálogo divide o maior eixo da caixa de
cada recorte até caber nessa margem operacional. Sem simplificação ou
substituição do limite por retângulo. A malha grande usa segmentos
planos em EPSG:4326 e chave própria de cache, versão 2. O particionamento
limita-se a 32 recortes por coleção e 12 níveis. Cada consulta retorna
metadados por feição. Dentro de cada coleção o mesmo `system:index`
conta uma vez, mesmo em duas partes. Índices diferentes no mesmo dia
continuam distintos. Uma resposta inconsistente interrompe a publicação.
Áreas menores mantêm a interpretação anterior e o cache v1.

| Área | GeoJSON compacto em bytes | Partes consultáveis | Maior expressão EE em bytes |
|---|---:|---:|---:|
| Mato Grosso do Sul | 490.324 | 1 | 892.659 |
| Brasil | 15.288.539 | 14 | 3.366.537 |

A diferença simétrica entre a união dos recortes brasileiros e a geometria
de entrada foi 3,27 × 10⁻¹⁷ grau². É um diagnóstico numérico no plano
de recorte. A verificação utilizou a serialização do cliente Python EE
com catálogo de algoritmos local e resposta simulada, em 01/09/2020.
O servidor pode impor outros limites. A homologação remota de UF, país
e desenho manual foi concluída na [primeira rodada autenticada](RESULTADOS_PILOTO.md).

Na consulta **real** do Pantanal preservada em 20/12/2026, o cache local
reproduziu 2.468 IDs e 41.652 registros em 2020. O 24194371 tem 18.152
registros dentro da AOI e 18.175 no evento completo. Não confundir uma
seleção espacial com o recorte do evento usado para calcular indicadores.

```bash
python -m scripts.homologar_catalogo execucoes/catalogo_globfire --aoi execucoes/catalogo_globfire/limites/Pantanal_ibge2019_direto.json --inicio 2020-01-01 --fim 2020-12-31
python -m scripts.homologar_catalogo execucoes/catalogo_globfire --regiao UF:MS --consultar
python -m scripts.homologar_catalogo execucoes/catalogo_globfire --regiao Brasil --consultar
python -m scripts.homologar_catalogo execucoes/catalogo_globfire --aoi desenho.geojson --consultar
```

Os três últimos comandos refazem consultas de metadados de um dia
(01/09/2020) e verificam a releitura sem rede. O primeiro opera apenas
em cache. Um desenho é Polygon ou MultiPolygon em WGS84, avulso ou
dentro de uma Feature. Os novos caches guardam também SHA da lista.
Os antigos continuam sujeitos à validação de estrutura e calendário.

## Piloto definido sem inspecionar desfechos

O [manifesto de candidatos](candidatos_e5.json) registra a amostra
operacional, sem início de aquisição. O universo contém 2.460 IDs após
exclusão dos oito eventos de desenvolvimento. O número de datas
observadas na AOI separa uma data, 2–7, 8–30 e 31 ou mais. Esses cortes
distinguem a ausência de pares e três comprimentos de série. Não são
limiares físicos. Por estrato selecionamos três candidatos para três
rodadas pequenas, com um ID por estrato em cada uma, ordenados pelo
SHA-256 de `pantanal-2020-piloto-1/ANO/ID`. O desenho balanceia a
cobertura de durações. Não estima prevalência regional.

| Rodada | 1 | 2–7 | 8–30 | 31+ |
|---|---|---|---|---|
| 1 | 23964116 | 24477718 | 24477569 | 23963872 |
| 2 | 24341960 | 23872332 | 24341273 | 24477909 |
| 3 | 24478264 | 23963822 | 24478472 | 24106573 |

```bash
python -m scripts.planejar_validacao execucoes/catalogo_globfire/46379f108467336db1e732b02038076b33a1f47cc0c053f8ba101786fd25409b.json
```

Antes de acessar resultados, conferir outras exposições de desenvolvimento
com `--excluir` e versionar qualquer mudança da lista. Em cada rodada,
no máximo quatro eventos, sequenciais, sem repetição automática. Em falha
de integridade, quota ou autenticação, suspender aquisições, conservar
logs e hashes e manter o caso no denominador. Não substituir falhas.
Registrar tempo, memória, consultas, disponibilidade, contagem efetiva de
datas do evento inteiro, área final, forma, componentes, fusões e
representatividade conforme [protocolo](PROTOCOLO_VALIDACAO_E5.md).
Datas no recorte podem diferir das datas do evento inteiro. Registrar a
diferença sem reatribuir o estrato após ver os resultados. Para uma data,
apenas verificações espaciais. Para as demais, apenas pares P2 observados.
As comparações de E4 são exploratórias. O piloto não estipula poder
estatístico nem aprova uma seleção científica definitiva.

O sorteio antecedeu as aquisições. [Os 12 eventos foram conferidos em três rodadas](RESULTADOS_PILOTO.md). O arquivo público anual
[GWIS de 2020](https://gwis.jrc.ec.europa.eu/apps/country.profile/downloads)
inspecionado traz uma camada com geometria, início, fim e área, com IDs
entre 16.783.145 e 17.645.818. Ele não contém os IDs do manifesto nem
os perímetros diários necessários. Não o reutilizar como se fosse a
mesma coleção.

## Continuação do piloto

O [piloto](RESULTADOS_PILOTO.md) foi concluído. Quem já dispõe dos três relatórios deve usar a [consolidação offline](RESULTADOS_PILOTO.md#conferência-de-relatórios-recebidos). As instruções seguintes servem para reproduzir o procedimento em instalações incompletas. Para a terceira rodada, use o PowerShell na mesma raiz e preserve o ambiente, o plano, os ZIPs, as pastas de aquisição e os dois relatórios anteriores.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.homologar_piloto --consultar --rodada 3
```

O comando confere os relatórios e as publicações das duas rodadas anteriores. Processa 24478264, 23963822, 24478472 e 24106573 em sequência. O relatório fica em `execucoes/homologacao_piloto/rodada-3.json`. Para instalações que concluíram apenas a primeira rodada, use primeiro `--rodada 2` e confira o relatório antes de prosseguir. O atalho da rodada 1 não avança a sequência.

## Rodada assistida em 21/12/2026

Na raiz do projeto atualizado, em uma máquina Windows com Python 3.11 ou superior, `EE_PROJECT_ID` configurado no `.env` e OAuth do Earth Engine já ativo, execute uma vez no PowerShell.

```powershell
.\HOMOLOGAR_GEE.cmd
```

O atalho instala o ambiente compacto, verifica os três recortes do catálogo em 01/09/2020 e a releitura de cada resposta sem rede. Em seguida processa apenas a primeira rodada, até quatro IDs, um por vez. Pode consumir a quota do projeto e usar assets temporários de lote. Não é necessário disponibilizar credenciais ou a pasta de execução. Se o OAuth ainda não existir, siga o [guia de configuração](../README.md) na própria máquina.

O relatório local fica em `execucoes/homologacao_piloto/rodada-1.json`. Uma consulta autêntica deve registrar `origem` igual a `GEE`, SHA da AOI e dos eventos e `cache_identico` verdadeiro em cada área. O modo local pode informar `cache local`, que só documenta a releitura. O relatório registra os IDs planejados mesmo em interrupções. Um evento conferido passou por verificação de aquisição gravada, geometria, linhagem, fórmulas e ZIP. O resumo informa pares com e sem comparação direcional por evento. A memória RSS é amostrada a cada 0,2 s no processo de Python. A duração inclui o processamento e as auditorias. Páginas e estratégia indicam volume de trabalho, sem estimar cobrança do servidor.

A CLI usa `--consultar` para permitir a aquisição. Sem a opção, exige insumos locais. Com o ambiente compacto ativo, estes comandos exercitam, respectivamente, o modo local e a primeira rodada com acesso remoto.

```bash
python -m scripts.homologar_piloto --rodada 1
python -m scripts.homologar_piloto --consultar --rodada 1
```

Em falha, confira a chave `interrupcao` e a mensagem no terminal antes de repetir. Se o ambiente for interrompido abruptamente, consulte a última gravação. Não apague a aquisição nem os checkpoints. A repetição preserva o relatório parcial e verifica o cache já obtido. Publicações completas são reutilizadas e auditadas. O controle local impede duas rodadas simultâneas. Uma rodada concluída verifica a integridade dos arquivos e retorna sem nova aquisição.

Depois de revisar os resultados, a mesma CLI permite `--rodada 2` e posteriormente `--rodada 3`, sempre exigindo sucesso das anteriores com o mesmo plano e código. Não existe avanço automático. Dentro do PowerShell, pode-se usar `.\.venv-patches\Scripts\python.exe` no lugar de `python`. Mudança de código, corrupção, interrupção ou alteração do plano exige revisão antes de prosseguir. Um resultado `concluida` indica a conclusão operacional da rodada. Os limites científicos da [validação E5](PROTOCOLO_VALIDACAO_E5.md) continuam valendo.
