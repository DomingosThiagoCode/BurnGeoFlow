"""Regressão dos agregados públicos, sem depender das execuções privadas."""
import csv
from pathlib import Path
from statistics import mean, median
import unittest

from scripts import relatorio_e5 as e

DOC = Path(__file__).resolve().parents[1] / "docs/confirmacao"


class RelatorioE5(unittest.TestCase):
    def setUp(self):
        with (DOC / "eventos_e5.csv").open(encoding="utf8", newline="") as arq:
            self.dados = list(csv.DictReader(arq))

    def test_cobertura_e_denominadores(self):
        candidatos = e.e5.amostra()
        self.assertEqual([int(r["id"]) for r in self.dados], [c["id"] for c in candidatos])
        for r, c in zip(self.dados, candidatos):
            self.assertEqual(int(r["lote"]), c["rodada"])
            self.assertEqual(int(r["datas_aoi"]), c["datas_aoi"])
            self.assertEqual(r["estrato"], c["estrato"])
            n = int(r["concentracoes"])
            self.assertEqual(int(r["datas_p2"]) + int(r["sem_par_p2"]), int(r["datas_p1"]))
            self.assertEqual(n + int(r["sem_ganho"]), int(r["datas_p2"]) - 1)
            self.assertEqual(bool(r["teste"]), n >= 24)
            for k in e.MODELOS:
                self.assertEqual(bool(r["eam_" + k]), n >= 24)
        for chave, total in dict(datas_p1=532, datas_p2=492, direcoes=454, verificacoes=103573,
                                 sem_ganho=22, convergencias=369, reparos_projecao=132,
                                 ajustes_bic=29268, teste=166).items():
            self.assertEqual(sum(int(r[chave] or 0) for r in self.dados), total, chave)

    def test_efeitos_etiquetas_e_influencia(self):
        for r in self.dados:
            for k in e.MODELOS:
                r["eam_" + k] = float(r["eam_" + k]) if r["teste"] else None
        self.assertEqual(e.figura(self.dados), (DOC / "comparacao_e5.svg").read_text(encoding="utf8"))
        for ref, melhores, centro, media in [
            ("p1_representatividade", 10, -0.0305357221, -0.0373702786),
            ("p1", 10, -0.0306525049, -0.0372955431),
            ("media", 6, -0.0058864507, 0.0000206199),
        ]:
            dif = [r["eam_com_tr"] - r["eam_" + ref] for r in self.dados if r["teste"]]
            self.assertEqual(len(dif), 11)
            self.assertEqual(sum(v < 0 for v in dif), melhores)
            self.assertAlmostEqual(median(dif), centro, 9)
            self.assertAlmostEqual(mean(dif), media, 9)
            sem_um = [median(dif[:j] + dif[j+1:]) for j in range(len(dif))]
            if ref == "p1_representatividade":
                self.assertAlmostEqual(min(sem_um), -0.0336064306, 9)
                self.assertAlmostEqual(max(sem_um), -0.0289113985, 9)
            elif ref == "media":
                self.assertLess(min(sem_um), 0)
                self.assertGreater(max(sem_um), 0)
