"""Atalho interativo para o mesmo exportador da API."""

import os
import sys
from pathlib import Path
from shutil import copy2

from executar_pipeline import main, ROOT


def baixar():
    os.chdir(ROOT)
    while True:
        numero = input("ID GlobFire (Enter encerra): ").strip()
        if not numero:
            return
        if (
            not numero.isascii()
            or not numero.isdecimal()
            or not 0 < int(numero) <= 2147483647
        ):
            print("Informe o ID numérico do incêndio.")
            continue
        numero = str(int(numero))
        pasta = ROOT / "execucoes" / numero
        nome = "P1_componentes_" + numero + ".geojson"
        cache = [
            pasta / "patches" / "aquisicao_p1" / nome,
            pasta / "patches" / "aquisicao" / nome,
            pasta / "dados" / ("estudo_caso_" + numero) / nome,
            ROOT / "dados" / ("estudo_caso_" + numero) / nome,
        ]
        args = ["--id", numero, "--patches"]
        local = input("P1 local opcional (Enter usa cache ou GEE): ").strip().strip('"')
        if local:
            args += ["--p1", local]
        elif not any(f.is_file() for f in cache):
            ano = input("Ano 2001-2020 (Enter procura automaticamente): ").strip()
            if ano:
                if not ano.isdecimal() or not 2001 <= int(ano) <= 2020:
                    print("Ano fora do intervalo da coleção.")
                    continue
                args += ["--ano", ano]
            from dotenv import load_dotenv

            load_dotenv(ROOT / ".env")
            projeto = (
                os.environ.get("EE_PROJECT_ID")
                or input(
                    "ID do projeto Google Cloud com Earth Engine habilitado: "
                ).strip()
            )
            if not projeto:
                print("Projeto obrigatório para consultar o GEE.")
                continue
            os.environ["EE_PROJECT_ID"] = projeto
            args += ["--projeto", projeto, "--autenticar"]
        if main(args) == 0:
            z = max(
                (pasta / "patches").glob("*/BurnGeoFlow_" + numero + ".zip"),
                key=lambda f: f.stat().st_mtime_ns,
            )
            saida = ROOT / "Downloads"
            saida.mkdir(exist_ok=True)
            alvo = saida / z.name
            if alvo.exists():
                alvo = saida / (z.stem + "_" + z.parent.name + ".zip")
            copy2(z, alvo)
            print("Arquivo pronto:", alvo)
            if sys.platform == "win32" and os.environ.get("BURNGEOFLOW_SEM_EXPLORER") != "1":
                os.startfile(str(saida))
        else:
            print(
                "Exportação interrompida. Confira a mensagem acima e tente novamente."
            )


if __name__ == "__main__":
    baixar()
