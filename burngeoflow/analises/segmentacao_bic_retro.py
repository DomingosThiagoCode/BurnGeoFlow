"""Comparação exploratória BIC de tendências da área acumulada P1 (D-012).

Não é uma regra confirmatória, não escolhe fases físicas e não modifica
a série ou a seleção P2. Os limites científicos são argumentos explícitos.
"""
from __future__ import annotations

from datetime import date
from math import isfinite, log, pi
from typing import Iterable

import numpy as np

MODELOS = ("continuo", "interceptos_independentes")
VERSAO = "bic-p1-exploratorio-1"


def _serie(linhas):
    dias, areas = [], []
    for r in linhas:
        d = date.fromisoformat(r["data"])
        a = float(r["total_km2"])
        if (dias and d <= dias[-1]) or not isfinite(a) or a <= 0:
            raise ValueError("P1 exige datas crescentes únicas e áreas finitas positivas")
        dias.append(d)
        areas.append(a)
    if not dias:
        raise ValueError("Série P1 vazia")
    return dias, np.array([(d-dias[0]).days for d in dias], dtype=float), np.array(areas)


def _quebras(x, min_obs, min_dias, max_quebras, limite_candidatos):
    """Enumera partições admissíveis; o modelo nulo sempre é comparado.

    O limite é operacional: excedê-lo aborta a comparação completa,
    nunca escolhe o melhor de uma amostra truncada de quebras.
    """
    n = len(x)
    qtd = 0
    yield ()
    if max_quebras == 0:
        return

    def admissivel(a, b):
        return b-a >= min_obs and x[b-1]-x[a] >= min_dias

    def visitar(a, prefixo):
        nonlocal qtd
        if len(prefixo) >= max_quebras:
            return
        for b in range(a+min_obs, n-min_obs+1):
            if not admissivel(a,b):
                continue
            cortes = (*prefixo,b)
            # Um sufixo curto demais não pode conter outro segmento válido.
            if not admissivel(b,n):
                break
            qtd += 1
            if qtd > limite_candidatos:
                raise ValueError("Limite de candidatos excedido; comparação não realizada")
            yield cortes
            yield from visitar(b,cortes)

    yield from visitar(0,())


def _matriz(t, cortes, familia):
    if familia == "continuo":
        colunas = [np.ones(len(t)), t] + [np.maximum(0.,t-t[i]) for i in cortes]
    else:
        colunas = []
        limites = (0,*cortes,len(t))
        for a,b in zip(limites,limites[1:]):
            dentro = np.zeros(len(t))
            dentro[a:b] = 1
            colunas.extend([dentro, dentro*t])
    return np.column_stack(colunas)


def _inovacoes(valores, phi):
    saida=valores.copy()
    if phi is not None:
        pesos=phi if valores.ndim==1 else phi[:,None]
        saida[1:]=(valores[1:]-pesos*valores[:-1])/np.sqrt(1.-pesos**2)
    return saida


def _ajuste(t, y, cortes, familia, phi=None):
    """MMQ em coordenadas normalizadas; nenhuma alteração da SSE.

    Var. gaussiana comum desconhecida. O critério de precisão de ponto
    flutuante detecta resíduo indistinguível da resolução numérica da
    regressão; não é uma tolerância espacial nem um piso de variância.
    Modelos nessa situação não recebem BIC finito.
    """
    n = len(y)
    m = len(cortes)
    p = (2+m) if familia == "continuo" else 2*(m+1)
    k = p+m+1  # coeficientes, quebras pesquisadas, variância
    if n <= k:
        return dict(n=n,k=k,status="observacoes_insuficientes_para_parametros")
    X = _matriz(t,cortes,familia)
    y0 = float(y[0])
    escala = float(np.max(np.abs(y-y0)))
    if escala == 0:
        return dict(n=n,k=k,status="variancia_residual_degenerada",sse_km4=0.)
    yy = (y-y0)/escala
    # A primeira observação tem distribuição estacionária marginal.
    # As demais são condicionais ao resíduo da observação anterior.
    Z=_inovacoes(X,phi)
    alvo=_inovacoes(yy,phi)
    beta, _, posto, sing = np.linalg.lstsq(Z,alvo,rcond=None)
    if posto != p:
        return dict(n=n,k=k,status="matriz_sem_posto_completo",posto=int(posto))
    ajustado = X@beta
    res = yy-ajustado
    inovacoes = _inovacoes(res,phi)
    sse = float(np.dot(inovacoes,inovacoes)*escala**2)
    # Escala de erro numérico do problema normalizado, exposta no relatório.
    # Não transforma SSE pequeno em valor positivo arbitrário.
    limite = (np.finfo(float).eps * max(X.shape) *
              (np.linalg.norm(alvo)+np.linalg.norm(Z,ord=2)*np.linalg.norm(beta)))
    if np.linalg.norm(inovacoes) <= limite or sse == 0:
        return dict(n=n,k=k,status="variancia_residual_degenerada_ou_numerica",
                    sse_km4=sse,limite_numerico_norma_residuo=float(limite))
    sigma2 = sse/n
    loglike = -0.5*n*(log(2*pi)+1+log(sigma2))
    logdet = float(np.log1p(-phi**2).sum()) if phi is not None else 0.
    loglike -= 0.5*logdet
    bic = k*log(n)-2*loglike
    return dict(n=n,k=k,status="comparavel",sse_km4=float(np.dot(res,res)*escala**2),
                soma_quadrados_inovacoes_km4=sse,log_determinante_correlacao=logdet,
                variancia_mle_km4=sigma2,log_verossimilhanca=loglike,bic=bic,
                _ajustado=ajustado*escala+y0,_residuos=res*escala,
                _beta=beta*escala)


def _diagnostico_residuos(res, x):
    a,b=res[:-1],res[1:]
    corr=None
    if len(a)>1 and np.std(a)>0 and np.std(b)>0:
        corr=float(np.corrcoef(a,b)[0,1])
        if not isfinite(corr):
            corr=None
    dt=np.diff(x)
    return dict(correlacao_residuos_consecutivos=corr,
                intervalos_dias_min=float(dt.min()),intervalos_dias_max=float(dt.max()),
                intervalos_distintos=len(set(dt)),
                observacao="Diagnóstico por ordem de observação, não autocorrelação em lag temporal fixo.")


def comparar(linhas: Iterable[dict], *, min_observacoes: int,
             min_dias: int, max_quebras: int, limite_candidatos: int=100_000, rho_diario: float=0.):
    """Compara famílias na mesma série de áreas WGS84, sem usar P2."""
    if (type(min_observacoes) is not int or min_observacoes<2 or
        type(min_dias) is not int or min_dias<0 or
        type(max_quebras) is not int or max_quebras<0 or
        type(limite_candidatos) is not int or limite_candidatos<1):
        raise ValueError("Restrições de candidatos inválidas")
    if type(rho_diario) not in (int,float) or not 0 <= rho_diario < 1:
        raise ValueError("Correlação diária fixa deve estar em [0,1)")
    dias,x,y = _serie(linhas)
    phi=rho_diario**np.diff(x) if rho_diario else None
    n=len(dias)
    resposta=dict(versao=VERSAO,status="observacoes_insuficientes",
                  interpretacao="Exploratória; fases não são regimes físicos do fogo.",
                  modelo_erro="gaussiano_independente_variancia_comum_desconhecida",
                  unidade_area="km2 WGS84",n=n,validacao_externa=False,
                  parametros=dict(min_observacoes_por_segmento=min_observacoes,
                                  min_dias_entre_primeira_ultima_observacao=min_dias,
                                  max_quebras=max_quebras,limite_candidatos_com_quebra=limite_candidatos),
                  candidatos=[],melhor_comparavel=None,selecionado=None)
    resposta["parametros"]["rho_diario_fixo"]=rho_diario
    if phi is not None:
        resposta.update(versao="bic-p1-ar1-exploratorio-1",
                        modelo_erro="gaussiano_estacionario_ar1_tempo_em_dias_rho_fixo")
    if n<=3:
        return resposta
    t=x/x[-1]
    melhor=None
    degenerados=0
    for cortes in _quebras(x,min_observacoes,min_dias,max_quebras,limite_candidatos):
        # O modelo sem quebra é matematicamente comum às duas famílias.
        # Avaliar uma única vez evita duplicar a mesma hipótese no ranking.
        for familia in (MODELOS if cortes else ("continuo",)):
            fit=_ajuste(t,y,cortes,familia,phi)
            c=dict(familia=("linear_sem_quebra" if not cortes else familia),
                   indices_quebra=list(cortes),quebras=[dias[i].isoformat() for i in cortes],
                   **{k:v for k,v in fit.items() if not k.startswith("_")})
            resposta["candidatos"].append(c)
            if c["status"].startswith("variancia_residual_degenerada"):
                degenerados+=1
            if c["status"]=="comparavel":
                if melhor is None or c["bic"]<melhor[0]["bic"]:
                    melhor=(c,fit,cortes)
    resposta["numero_candidatos"]=len(resposta["candidatos"])
    resposta["numero_degenerados"]=degenerados
    if melhor:
        c,fit,cortes=melhor
        resposta["melhor_comparavel"]=dict(c)
        resposta["diferenca_bic_modelo_nulo"]=(
            next((r["bic"]-c["bic"] for r in resposta["candidatos"]
                  if not r["quebras"] and r["status"]=="comparavel"),None))
        resposta["empates_bic_exatos"]=[dict(a) for a in resposta["candidatos"]
                                      if a["status"]=="comparavel" and a["bic"]==c["bic"]]
    if degenerados:
        resposta["status"]="comparacao_inconclusiva_variancia_degenerada"
        return resposta
    if melhor is None:
        resposta["status"]="nenhum_candidato_comparavel"
        return resposta
    if len(resposta["empates_bic_exatos"])>1:
        resposta["status"]="comparacao_inconclusiva_empate_exato"
        return resposta
    c,fit,cortes=melhor
    limites=(0,*cortes,n)
    betas=fit["_beta"]
    slopes=([betas[1]+sum(betas[2:2+i]) for i in range(len(limites)-1)]
            if c["familia"]!="interceptos_independentes" else
            [betas[2*i+1] for i in range(len(limites)-1)])
    fases=[dict(fase=i+1,inicio=dias[a].isoformat(),fim=dias[b-1].isoformat(),
                observacoes=b-a,duracao_dias=float(x[b-1]-x[a]),
                tendencia_km2_dia=float(slopes[i]/x[-1]),
                variacao_observada_km2=float(y[b-1]-y[a]))
           for i,(a,b) in enumerate(zip(limites,limites[1:]))]
    resposta["status"]="exploratorio_selecionado"
    resposta["selecionado"]={**c,"fases":fases,
                            "diagnostico_residuos":_diagnostico_residuos(fit["_residuos"],x),
                            "diagnostico_inovacoes":_diagnostico_residuos(_inovacoes(fit["_residuos"],phi),x),
                            "ajustados":[dict(data=d.isoformat(),area_km2=float(aa),residuo_km2=float(rr))
                                          for d,aa,rr in zip(dias,fit["_ajustado"],fit["_residuos"])]}
    return resposta


def alinhar_transicoes_p2(resultado, linhas):
    """Somente depois do ajuste P1: transições cruzando quebras são sinalizadas."""
    if resultado["selecionado"] is None:
        return []
    quebras = resultado["selecionado"]["quebras"]
    datas = [r["data"] for r in linhas if r.get("rank_p2") not in (None,"")]
    return [dict(data_anterior=a,data_atual=b,
                 fase_anterior=1+sum(q<=a for q in quebras),
                 fase_atual=1+sum(q<=b for q in quebras),
                 cruza_quebra=any(a<q<=b for q in quebras))
            for a,b in zip(datas,datas[1:])]
