import unittest

from scripts.avaliar_sensibilidade_reparos import avaliar


class SensibilidadeReparosTests(unittest.TestCase):
    def dados(self):
        a=dict(id_incendio=1,sha256_p1="sha",definicao_laea_proj4="laea",falhas=0,
               variantes_nao_comparaveis=0,componentes_data=2,reparos=1,
               registros=[dict(data="2020-01-02",rank=1,area_linework_m2=100,
                               area_structure_m2=100,perimetro_invalido_referencia_m=40,
                               delta_perimetro_linework_m=0,delta_perimetro_structure_m=-4)])
        m=lambda d,area,per,reparo: dict(data=d,rank=1,area_laea_km2=area/1e6,
                                        perimetro_laea_km=per/1000,reparo_projecao=reparo)
        i=dict(versao="indicadores-retro-3",id_incendio=1,assinatura={"sha256_p1":"sha"},
               projecao={"definicao_laea_proj4":"laea"},
               metricas_patch=[m("2020-01-01",25,20,False),m("2020-01-02",100,40,True)],
               pontos=[dict(data=d,rank_p2=1) for d in ("2020-01-01","2020-01-02")],
               indicadores=[dict(data_anterior="2020-01-01",data_atual="2020-01-02",
                                 rank_anterior=1,rank_atual=1)])
        return a,i

    def test_variacao_perimetro_e_razao_forma(self):
        a,i=self.dados()
        r=avaliar(a,i)
        self.assertEqual(r["total_reparos_p2"],1)
        self.assertTrue(r["assinatura_indicadores_verificada"])
        self.assertAlmostEqual(r["maximos_p2"]["indice_forma"]["delta_pct"],-10)
        self.assertAlmostEqual(r["maximos_razoes_p2"]["razao_forma"]["delta_pct"],-10)
        self.assertEqual(r["maximos_razoes_p2"]["razao_area"]["delta_pct"],0)

    def test_sem_reparos_e_assinatura_ausente(self):
        a,i=self.dados()
        a.update(registros=[],reparos=0)
        i["metricas_patch"][-1]["reparo_projecao"]=False
        del i["assinatura"]
        r=avaliar(a,i)
        self.assertIsNone(r["maximos_p1"]["area_m2"])
        self.assertEqual(r["transicoes_p2_afetadas"],0)
        self.assertFalse(r["assinatura_indicadores_verificada"])

    def test_rejeita_incompatibilidades(self):
        for mut in ("id","sha","projecao","medida","conjunto","falhas"):
            a,i=self.dados()
            if mut=="id": a["id_incendio"]=2
            if mut=="sha": a["sha256_p1"]="diferente"
            if mut=="projecao": a["definicao_laea_proj4"]="outra"
            if mut=="medida": i["metricas_patch"][-1]["area_laea_km2"]=0.001
            if mut=="conjunto": i["metricas_patch"][-1]["reparo_projecao"]=False
            if mut=="falhas": a["falhas"]=1
            with self.subTest(mut=mut), self.assertRaises(ValueError): avaliar(a,i)
