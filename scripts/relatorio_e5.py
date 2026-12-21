"""Reproduz a tabela e a figura da confirmação a partir do relatório conferido."""
from argparse import ArgumentParser
import csv
from io import StringIO
import json
from pathlib import Path
from statistics import median

from scripts import confirmar_e5 as e5

MODELOS = ("media", "p1", "p1_representatividade", "com_tr")


def linhas(relatorio, manifesto):
    candidatos = e5.amostra()
    d = e5.conferir(relatorio, candidatos)
    if d["manifesto"] != json.loads(manifesto.read_bytes()):
        raise ValueError("O manifesto da origem difere do incorporado ao relatório")
    if d.get("interrupcao") or len(d["resultados"]) != len(candidatos):
        raise ValueError("Confirmação incompleta")
    dados = []
    for c, i in zip(candidatos, d["resultados"], strict=True):
        r = e5.linha(i, c)
        a = i["avaliacao"]
        b = a["concentracao_por_blocos"]
        f = i["conferencia"]
        if (f["sha256_bruto"] != f["sha256_bruto_original"]
                or f["sha256_p1"] != f["sha256_p1_original"]):
            raise ValueError(f"Reprodução da aquisição divergente em {i['id']}")
        linha = dict(lote=c["rodada"], id=c["id"], estrato=c["estrato"], datas_aoi=c["datas_aoi"],
                     registros_aoi=c["registros_aoi"], registros_fonte=i["aquisicao"]["registros_fonte"],
                     inicio=i["inicio_p1"], fim=i["fim_p1"], datas_p1=i["datas_p1"], datas_p2=i["datas_p2"],
                     sem_par_p2=a["sem_par_p2"], sem_ganho=a["sem_ganho"], direcoes=a["tr_igt"]["n"],
                     concentracoes=a["concentracao"]["n"], teste=b["n"] if b else None)
        for k in MODELOS:
            linha["eam_" + k] = b["mae"][k] if b else None
        linha.update({k: r[k] for k in (
            "area_final_km2", "forma_final", "menor_representatividade_pct", "max_patches",
            "componentes", "convergencias", "lacunas_dias", "reparos_projecao", "verificacoes",
            "paginas", "segundos", "pico_rss_amostrado_bytes", "bic", "discordancia_maxima_graus",
            "pares_direcionais_com_convergencia", "pares_direcionais_sem_convergencia")})
        linha.update(nova_p2_km2=i["balanco_p2"]["nova_km2"],
                     incorporada_p2_km2=i["balanco_p2"]["incorporada_km2"],
                     ajustes_bic=sum(s["candidatos"] for s in i["segmentacao"]["cenarios"]))
        dados.append(linha)
    return dados


def tabela(dados):
    buf = StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(dados[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(dados)
    return buf.getvalue()


def numero(x):
    return f"{x:+.4f}".replace(".", ",").replace("-", "−")


def figura(dados):
    """Dois painéis na mesma escala, com alinhamento por evento."""
    casos = [r for r in dados if r["teste"]]
    if not casos:
        raise ValueError("Sem comparações por blocos")
    def diferenca(r, ref="eam_p1_representatividade"):
        return r["eam_com_tr"] - r[ref]
    casos.sort(key=diferenca)
    height = 220 + 38 * len(casos)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="{height}" viewBox="0 0 1080 {height}">',
           '<title>Diferença de erro absoluto médio por incêndio</title>',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<g font-family="DejaVu Sans, sans-serif" fill="#183249">']
    def texto(x, y, s, tamanho=16, peso=400, ancora="start"):
        svg.append(f'<text x="{x}" y="{y}" font-size="{tamanho}" font-weight="{peso}" text-anchor="{ancora}">{s}</text>')
    texto(25, 38, "Quanto muda o erro ao usar movimento e forma?", 26, 700)
    texto(25, 69, "Erro do modelo ampliado menos o da referência. À esquerda do zero, o erro diminui.", 17)
    texto(25, 114, "Incêndio", 17, 700)
    for j, r in enumerate(casos):
        y = 154 + 38 * j
        if j % 2 == 0:
            svg.append(f'<rect x="16" y="{y-24}" width="1048" height="37" fill="#f0f5f8"/>')
        texto(25, y, r["id"])
    refs = [(337, "eam_p1_representatividade", "P1 + representatividade do P2"),
            (797, "eam_media", "Média do treino")]
    limite = max(abs(diferenca(r, ref)) for _, ref, _ in refs for r in casos)
    for x, ref, nome in refs:
        texto(x, 114, nome, 17, 700, "middle")
        svg.append(f'<path d="M{x} 123 V{height-81}" stroke="#628098" stroke-width="1.5"/>')
        valores = [diferenca(r, ref) for r in casos]
        for j, v in enumerate(valores):
            y = 154 + 38 * j
            w = round(125 * abs(v) / (limite or 1), 3)
            cor = "#00796f" if v < 0 else "#b34722"
            svg.append(f'<rect x="{x-w if v<0 else x}" y="{y-15}" width="{w}" height="18" fill="{cor}"/>')
            texto(x-w-6 if v<0 else x+w+6, y, numero(v), 15, 400, "end" if v<0 else "start")
        texto(x, height-48, "Mediana " + numero(median(valores)), 16, 700, "middle")
    texto(25, height-14, f"Pantanal 2020  ·  {len(casos)} de {len(dados)} eventos com pelo menos 24 concentrações definidas  ·  Mesmo peso por incêndio", 14)
    return "\n".join(svg + ["</g></svg>", ""])


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("relatorio", type=Path)
    ap.add_argument("manifesto", type=Path)
    ap.add_argument("--saida", type=Path, required=True, help="Uma nova pasta para as saídas")
    args = ap.parse_args()
    dados = linhas(args.relatorio, args.manifesto)
    arquivos = {"eventos_e5.csv": tabela(dados), "comparacao_e5.svg": figura(dados)}
    args.saida.mkdir(parents=True, exist_ok=False)
    for nome, conteudo in arquivos.items():
        (args.saida / nome).write_bytes(conteudo.encode("utf8"))
