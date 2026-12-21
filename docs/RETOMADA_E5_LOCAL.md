# Retomar a confirmação em uma pasta local no Windows

Quando o P1 já está salvo e o Windows impede a gravação em `execucoes`, use uma pasta local fora da área sincronizada. O erro pode acontecer ao renomear a pasta de publicação ou ao atualizar `.retomada/.../estado.json`. Um ZIP produzido antes da conclusão dos indicadores não comprova que o caso passou na auditoria.

## Retomar o lote 1

Pare a execução anterior e use o PowerShell na mesma raiz do projeto com o mesmo ambiente de patches. Mantenha todos os arquivos da execução original. Não reinstale dependências e não execute `--congelar` outra vez.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5_local --lote 1 --consultar --retomar
```

O comando usa `%LOCALAPPDATA%\BurnGeoFlow\E5`. A primeira chamada requer uma interrupção compatível e a confirmação do operador por `--retomar`. Ele confere o manifesto, o código, o ambiente e as publicações anteriores. Em seguida, copia o relatório, o manifesto, as aquisições e apenas as publicações já conferidas. Reproduz a aquisição do caso interrompido a partir das páginas locais e verifica a cópia antes de usá-la. Se encontrar indicadores já publicados para o caso interrompido ou atividade posterior em outros casos na origem, interrompe para revisão.

O processo mantém os originais no lugar. Os arquivos temporários de cálculo e o ZIP parcial do caso interrompido ficam fora da cópia. Os indicadores desse caso são recalculados a partir de P1. `--consultar` permite consultar o GEE para os casos ainda sem dados do lote escolhido. Sem essa opção, o processamento para no primeiro caso sem insumos locais.

## Continuar na mesma base

Aguarde `Conferidos 4 de 16. Lotes completos 1` e revise o resultado. A partir da cópia, use sempre `scripts.confirmar_e5_local` para os lotes seguintes. O comando original sem `--base` voltaria à pasta antiga. Não mantenha duas execuções em paralelo.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5_local --lote 2 --consultar
```

Troque o número para 3 e depois 4, após a conferência de cada lote. Uma chamada para lote completo apenas verifica os resultados. Após uma nova interrupção, investigue a falha antes de acrescentar `--retomar` ao mesmo lote. O programa não substitui uma cópia local anterior.

Para uma pasta local diferente, escolha um destino novo e passe o mesmo `--base` em cada chamada. Mantenha a pasta original acessível para conferência do manifesto e dos resultados que deram origem à cópia.

## Relatório acumulado

Com o destino padrão, a conferência offline do arquivo local pode ser feita com o comando abaixo.

```powershell
.\.venv-patches\Scripts\python.exe -m scripts.confirmar_e5 --conferir "$env:LOCALAPPDATA\BurnGeoFlow\E5\confirmacao_e5\confirmacao.json"
```

Para a revisão remota, envie somente o arquivo `confirmacao.json` da base local. O [protocolo congelado](PROTOCOLO_VALIDACAO_E5.md) e a [amostra](amostra_confirmacao_e5.json) permanecem os mesmos.
