from scripts.planejar_validacao import plano, ASSET, AOI, estrato
import unittest


class Plano(unittest.TestCase):
    def test_limites(self):
        self.assertEqual(
            [estrato(k) for k in (1, 2, 7, 8, 30, 31)],
            ["1", "2-7", "2-7", "8-30", "8-30", "31+"],
        )

    def test_exclusoes_e_ordem(self):
        lista = [
            dict(
                ano=2020,
                id=k,
                primeira_data="2020-01-01",
                ultima_data="2020-01-01",
                dias_periodo=1,
                lacunas=0,
                datas_distintas=1,
                registros_na_aoi=1,
            )
            for k in (1, 2, 3, 4, 5, 24194371)
        ]
        d = dict(
            fonte=ASSET,
            aoi_sha256=AOI,
            regra="intersecao_AOI_IDate_UTC",
            inicio_efetivo="2020-01-01",
            fim_efetivo="2020-12-31",
            eventos=lista,
            consultado_utc="teste",
        )
        a = plano(d, [2])
        self.assertEqual(a["elegiveis"]["1"], 4)
        self.assertEqual(len(a["candidatos"]), 3)
        self.assertFalse({2, 24194371}.intersection(r["id"] for r in a["candidatos"]))
        self.assertEqual(
            a["candidatos"], plano(dict(d, eventos=lista[::-1]), [2])["candidatos"]
        )
        with self.assertRaises(ValueError):
            plano(dict(d, aoi_sha256="outra"))
        with self.assertRaises(ValueError):
            plano(dict(d, eventos=lista + lista))
