from datetime import date,timedelta
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from hashlib import sha256

from burngeoflow.analises.segmentacao_bic_retro import comparar,alinhar_transicoes_p2
from scripts.comparar_bic_p1 import executar


def linhas(x,y):
    d=date(2020,1,1)
    return [dict(data=(d+timedelta(days=i)).isoformat(),total_km2=v,rank_p2="1")
            for i,v in zip(x,y)]


class SegmentacaoTests(unittest.TestCase):
    def test_bic_inclui_variancia_e_usa_dias_reais(self):
        xs=[0,1,2,4,7,9]
        ys=[10+3*x+e for x,e in zip(xs,[.2,-.1,.1,-.2,.1,-.1])]
        r=comparar(linhas(xs,ys),min_observacoes=2,min_dias=0,max_quebras=0)
        c=r["selecionado"]
        self.assertEqual(c["familia"],"linear_sem_quebra")
        self.assertEqual(c["k"],3)
        n=len(xs)
        xm,ym=sum(xs)/n,sum(ys)/n
        slope=sum((a-xm)*(b-ym) for a,b in zip(xs,ys))/sum((a-xm)**2 for a in xs)
        sse=sum((b-ym-slope*(a-xm))**2 for a,b in zip(xs,ys))
        bic=3*math.log(n)+n*(math.log(2*math.pi)+1+math.log(sse/n))
        self.assertAlmostEqual(c["bic"],bic,places=9)
        self.assertAlmostEqual(c["fases"][0]["tendencia_km2_dia"],slope)
        self.assertEqual(c["fases"][0]["duracao_dias"],9)
        self.assertEqual(c["diagnostico_residuos"]["intervalos_dias_max"],3)

    def test_continuidade_com_mudanca_conhecida_e_nulo(self):
        xs=list(range(30))
        ys=[100+2*x+9*max(0,x-15)+(.2 if x%2 else -.2) for x in xs]
        r=comparar(linhas(xs,ys),min_observacoes=5,min_dias=4,max_quebras=1)
        c=r["selecionado"]
        self.assertEqual(c["familia"],"continuo")
        self.assertEqual(c["indices_quebra"],[15])
        self.assertEqual(c["k"],5)
        self.assertAlmostEqual(c["fases"][0]["tendencia_km2_dia"],2,delta=.03)
        self.assertAlmostEqual(c["fases"][1]["tendencia_km2_dia"],11,delta=.03)
        self.assertGreater(r["diferenca_bic_modelo_nulo"],0)
        self.assertEqual(next(a["k"] for a in r["candidatos"] if a["familia"]=="interceptos_independentes"),6)
        t=alinhar_transicoes_p2(r,linhas(xs,ys))
        self.assertEqual(sum(a["cruza_quebra"] for a in t),1)
        self.assertEqual(next(a["fase_atual"] for a in t if a["cruza_quebra"]),2)

    def test_descontinuidade_e_restricoes_de_duracao(self):
        xs=list(range(30))
        ys=[100+2*x+(100 if x>=14 else 0)+(.2 if x%2 else -.2) for x in xs]
        r=comparar(linhas(xs,ys),min_observacoes=5,min_dias=4,max_quebras=1)
        self.assertEqual(r["selecionado"]["familia"],"interceptos_independentes")
        self.assertEqual(r["selecionado"]["indices_quebra"],[14])
        outro=comparar(linhas(xs,ys),min_observacoes=5,min_dias=20,max_quebras=2)
        self.assertEqual(outro["numero_candidatos"],1)
        self.assertEqual(outro["selecionado"]["familia"],"linear_sem_quebra")

    def test_variancia_nula_nao_recebe_piso(self):
        for ys in ([4]*12,[4+2*x for x in range(12)]):
            r=comparar(linhas(list(range(12)),ys),min_observacoes=3,min_dias=0,max_quebras=1)
            self.assertIsNone(r["selecionado"])
            self.assertEqual(r["status"],"comparacao_inconclusiva_variancia_degenerada")
            self.assertGreater(r["numero_degenerados"],0)
            for c in r["candidatos"]:
                if c["status"].startswith("variancia_residual_degenerada"):
                    self.assertNotIn("bic",c)
            json.dumps(r,allow_nan=False)

    def test_data_unica_e_calendario_invalido(self):
        r=comparar(linhas([0],[1]),min_observacoes=3,min_dias=0,max_quebras=1)
        self.assertEqual(r["status"],"observacoes_insuficientes")
        self.assertEqual(r["candidatos"],[])
        for x,y in (([0,0],[1,2]),([2,0],[1,2]),([0,1],[1,float("nan")])):
            with self.assertRaises(ValueError):
                comparar(linhas(x,y),min_observacoes=3,min_dias=0,max_quebras=1)

    def test_limite_operacional_aborta_sem_selecao_truncada(self):
        xs=list(range(24));ys=[1+x*x+(.1 if x%2 else 0) for x in xs]
        with self.assertRaisesRegex(ValueError,"Limite de candidatos"):
            comparar(linhas(xs,ys),min_observacoes=3,min_dias=0,max_quebras=2,limite_candidatos=2)

    def test_p2_nao_influencia_ajuste_e_hash_protegido(self):
        xs=list(range(12));ys=[30+2*x+(.2 if x%2 else -.2) for x in xs]
        a=linhas(xs,ys)
        kwargs=dict(min_observacoes=4,min_dias=0,max_quebras=1)
        r=comparar(a,**kwargs)
        for i,b in enumerate(a):
            b.update(rank_p2="" if i<3 else "99",p2_km2=str(i*200))
        self.assertEqual(r,comparar(a,**kwargs))
        with TemporaryDirectory() as d:
            p=Path(d)
            serie="data,total_km2,rank_p2\n"+"".join(f"{r['data']},{r['total_km2']},{r['rank_p2']}\n" for r in a)
            (p/"serie.csv").write_text(serie,encoding="utf8")
            (p/"manifesto.json").write_text(json.dumps(dict(versao="patches-retro-1",id_incendio=123,
                datas_p1=12,sha256_serie=sha256(serie.encode()).hexdigest())))
            self.assertEqual(executar(p,**kwargs)["id_incendio"],123)
            (p/"serie.csv").write_text(serie+"\n")
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                executar(p,**kwargs)


if __name__=="__main__":
    unittest.main()
