import { type FormEvent, lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, AlertCircle, ArrowDownToLine, CheckCircle2,
  ChevronLeft, ChevronRight, Database, Layers, LoaderCircle,
  Menu, Pause, Play, RefreshCw, Search, X,
  LayoutDashboard, ChartColumn, Flame, ListFilter, Waypoints, Compass, Shapes,
} from "lucide-react";
import { ScientificPanels, type AbaCientifica } from "./components/ScientificPanels";
// Só importa MapLibre e WebGL quando o usuário solicita o mapa.
const MapPanel = lazy(() => import("./components/MapPanel").then(m => ({default: m.MapPanel})));
import { CatalogoPanel } from "./components/CatalogoPanel";
import { PatchPanels } from "./components/PatchPanels";
import { JobsPanel } from "./components/JobsPanel";
import { PipelineStatusPanel } from "./components/PipelineStatusPanel";
import {
  BASE_API, carregarAnalise, carregarGeometria, carregarResumo, carregarSerie, carregarTransicoes,
  formatarNumero, listarEventos, nomeDia, numero, urlSerieCSV,
} from "./services/api";
import { duracaoObservada } from "./utils/format";
import type { AnaliseEtapa4, Camada, Colecao, EventoListado, Linha, VisaoEvento } from "./types";

const ABAS = [
  { id: "geral", label: "Visão geral" },
  { id: "paisagem", label: "Paisagem" },
  { id: "expansao", label: "Expansão" },
  { id: "movimento", label: "Movimento" },
  { id: "direcoes", label: "Direções" },
  { id: "forma", label: "Forma" },
] as const;
type Aba = "geral" | AbaCientifica;
type Vista = "atlas" | "catalogo" | "jobs";
const ABAS_VALIDAS = new Set<Aba>(["geral","paisagem","expansao","movimento","direcoes","forma"]);
function rotaInicial(): { vista: Vista; aba: Aba } {
  if (typeof window === "undefined") return {vista:"atlas",aba:"geral"};
  const hash = window.location.hash.slice(1);
  if (hash === "catalogo") return {vista:"catalogo",aba:"geral"};
  if (hash === "processamento") return {vista:"jobs",aba:"geral"};
  if (hash.startsWith("analise/")) {
    const candidato = hash.slice("analise/".length) as Aba;
    if (ABAS_VALIDAS.has(candidato)) return {vista:"atlas",aba:candidato};
  }
  return {vista:"atlas",aba:"geral"};
}


function textoErro(erro: unknown): string {
  return erro instanceof Error ? erro.message : "Falha inesperada";
}

function Kpi({
  rotulo, valor, detalhe, classe,
}: {
  rotulo: string; valor: string; detalhe?: string; classe?: string;
}) {
  return (
    <div className={"kpi-card " + (classe ?? "")}>
      <span className="kpi-label">{rotulo}</span>
      <strong className="kpi-value">{valor}</strong>
      {detalhe && <span className="kpi-detail">{detalhe}</span>}
    </div>
  );
}

export default function App() {
  const [lista, setLista] = useState<EventoListado[]>([]);
  const [id, setId] = useState<number | null>(null);
  const idAtual = useRef(id);
  idAtual.current = id;
  const [revisao, setRevisao] = useState(0);
  const [buscaId, setBuscaId] = useState("");
  const [buscando, setBuscando] = useState(true);
  const tituloModulo = useRef<HTMLHeadingElement>(null);
  const [painelAberto, setPainelAberto] = useState(false);
  const [vista, setVista] = useState<Vista>(() => rotaInicial().vista);
  const [aba, setAba] = useState<Aba>(() => rotaInicial().aba);
  const [jobAtivo, setJobAtivo] = useState(false);
  const aoStatusJob = useCallback((ativo:boolean)=>setJobAtivo(ativo),[]);
  useEffect(() => {
    const sincronizar = () => {
      const rota = rotaInicial();
      setVista(rota.vista);
      setAba(rota.aba);
      setPainelAberto(false);
    };
    window.addEventListener("hashchange", sincronizar);
    return () => window.removeEventListener("hashchange", sincronizar);
  }, []);
  const navegar = (destino:Vista, abaDestino:Aba="geral") => {
    setVista(destino); setAba(abaDestino); setPainelAberto(false);
    setTocando(false);
    if (destino!=="atlas" || abaDestino!=="geral") {
      setMapaAtivo(false); setP1(null); setP2(null);
    }
    const hash = destino==="atlas" ? (abaDestino==="geral" ? "atlas" : "analise/"+abaDestino)
      : destino==="jobs" ? "processamento" : "catalogo";
    window.location.hash = hash;
    window.scrollTo({top:0,behavior:"auto"});
  };
  const [analise, setAnalise] = useState<AnaliseEtapa4 | null>(null);
  const [destaqueTR,setDestaqueTR]=useState<{ponto:string;dataAtual:string}|null>(null);
  const [carregandoAnalise, setCarregandoAnalise] = useState(false);
  const [erroAnalise, setErroAnalise] = useState<string | null>(null);
  const [resumo, setResumo] = useState<VisaoEvento | null>(null);
  const [serie, setSerie] = useState<Linha[]>([]);
  const [transicoes, setTransicoes] = useState<Linha[]>([]);
  const [data, setData] = useState("");
  const [mapaAtivo, setMapaAtivo] = useState(false);
  const [p1Ativo, setP1Ativo] = useState(true);
  const [p2Ativo, setP2Ativo] = useState(true);
  const [mapaBase, setMapaBase] = useState(true);
  const [p1, setP1] = useState<Colecao | null>(null);
  const [p2, setP2] = useState<Colecao | null>(null);
  const [carregandoEvento, setCarregandoEvento] = useState(false);
  const [carregandoMapa, setCarregandoMapa] = useState(false);
  const [erroEvento, setErroEvento] = useState<string | null>(null);
  const [erroMapa, setErroMapa] = useState<string | null>(null);
  const [mensagem, setMensagem] = useState("");
  const [tocando, setTocando] = useState(false);
  const [preliminares, setPreliminares] = useState<{data:string;area_p1_atributo_km2:number|null;area_p2_atributo_km2:number|null;numero_patches:number}[]>([]);
  const [etapasParciais, setEtapasParciais] = useState<Record<string,string>>({});
  useEffect(() => {
    setPreliminares([]); setEtapasParciais({});
    if (id === null || resumo?.id_incendio !== id || resumo.tem_series !== false) return;
    const ctrl = new AbortController();
    fetch(BASE_API + "/api/events/" + id + "/preliminares", {signal:ctrl.signal})
      .then(r => {if (!r.ok) throw new Error("Preliminares indisponíveis"); return r.json();})
      .then(r => {if(!ctrl.signal.aborted){setPreliminares(r.linhas);setEtapasParciais(r.etapas);}})
      .catch(() => undefined);
    return () => ctrl.abort();
  }, [id, resumo]);
  const [velocidade, setVelocidade] = useState(2);
  const cache = useRef(new Map<string, Colecao>());

  const atualizarLista = useCallback(() => {
    const abort = new AbortController();
    setBuscando(true);
    listarEventos(abort.signal)
      .then((itens) => {
        setLista(itens);
        setErroEvento(null);
        setId((prev) => prev ?? (itens.length ? itens[0].id_incendio : null));
      })
      .catch((err) => {
        if (err instanceof Error && err.name === "AbortError") return;
        setErroEvento("Não foi possível acessar a API: " + textoErro(err));
      })
      .finally(() => setBuscando(false));
    return () => abort.abort();
  }, []);

  useEffect(() => {
    return atualizarLista();
  }, [atualizarLista]);

  useEffect(() => {
    if (id === null) return;
    const abort = new AbortController();
    setCarregandoEvento(true);
    setErroEvento(null);
    setResumo(null);
    setSerie([]);
    setTransicoes([]);
    setAnalise(null);
    setCarregandoAnalise(false);
    setErroAnalise(null);
    setDestaqueTR(null);
    setP1(null);
    setP2(null);
    setData("");
    setTocando(false);
    setMapaAtivo(false);
    Promise.all([
      carregarResumo(id, abort.signal),
      carregarSerie(id, abort.signal),
      carregarTransicoes(id, abort.signal),
    ])
      .then(([info, rows, trs]) => {
        if (abort.signal.aborted) return;
        setResumo(info);
        setSerie(rows);
        setTransicoes(trs);
        setData(info.datas[info.datas.length - 1] ?? "");
        if(info.metodologia === "patches-retro-1") setMapaAtivo(true);
      })
      .catch((err) => {
        if (abort.signal.aborted) return;
        setErroEvento(textoErro(err));
      })
      .finally(() => {
        if (!abort.signal.aborted) setCarregandoEvento(false);
      });
    return () => abort.abort();
  }, [id, revisao]);

  useEffect(() => {
    if (id === null || vista !== "atlas" || carregandoEvento || resumo?.id_incendio !== id
        || (aba !== "movimento" && aba !== "direcoes" && aba !== "forma")
        || analise !== null || (resumo.metodologia === "patches-retro-1" && aba === "forma" && (resumo.datas_p2 ?? 0) < 2)) return;
    const ctrl = new AbortController();
    setCarregandoAnalise(true);
    setErroAnalise(null);
    carregarAnalise(id, ctrl.signal)
      .then(dados => { if (!ctrl.signal.aborted) setAnalise(dados); })
      .catch(erro => {
        if (!ctrl.signal.aborted) setErroAnalise(textoErro(erro));
      })
      .finally(() => { if (!ctrl.signal.aborted) setCarregandoAnalise(false); });
    return () => ctrl.abort();
  }, [id, vista, aba, analise, resumo, carregandoEvento, revisao]);

  const obterCamada = useCallback(async (
    identificador: number, dia: string, camada: Camada,
    signal?: AbortSignal,
  ): Promise<Colecao> => {
    const chave = identificador + ":" + dia + ":" + camada;
    const valor = cache.current.get(chave);
    if (valor) return valor;
    const dados = await carregarGeometria(identificador, dia, camada, signal);
    // Cache de poucas datas para não reter todas as coordenadas em RAM.
    cache.current.set(chave, dados);
    if (cache.current.size > 4) {
      const primeira = cache.current.keys().next().value;
      if (primeira !== undefined) cache.current.delete(primeira);
    }
    return dados;
  }, []);

  useEffect(() => {
    if (id === null || !data || !resumo || !mapaAtivo) return;
    const ctrl = new AbortController();
    setCarregandoMapa(true);
    setErroMapa(null);
    setP1(null);
    setP2(null);
    Promise.all([
      p1Ativo ? obterCamada(id, data, "p1", ctrl.signal) : Promise.resolve(null),
      p2Ativo ? obterCamada(id, data, "p2", ctrl.signal) : Promise.resolve(null),
    ])
      .then(([a, b]) => {
        if (!ctrl.signal.aborted) {
          setP1(a);
          setP2(b);
        }
      })
      .catch((erro) => {
        if (ctrl.signal.aborted) return;
        setErroMapa("Falha no mapa: " + textoErro(erro));
      })
      .finally(() => {
        if (!ctrl.signal.aborted) setCarregandoMapa(false);
      });
    return () => ctrl.abort();
  }, [id, data, resumo, mapaAtivo, p1Ativo, p2Ativo, obterCamada]);

  useEffect(() => {
    if (!tocando || !resumo || !data) return;
    const timer = window.setInterval(() => {
      setData((dia) => {
        const indice = resumo.datas.indexOf(dia);
        if (indice < 0 || indice >= resumo.datas.length-1) {
          setTocando(false);
          return dia;
        }
        return resumo.datas[indice+1];
      });
    }, 1300 / velocidade);
    return () => window.clearInterval(timer);
  }, [tocando, resumo, data, velocidade]);

  const indice = resumo ? resumo.datas.indexOf(data) : -1;
  const linha = useMemo(
    () => serie.find((r) => r.data === data) ?? null, [serie, data],
  );
  const transicao = useMemo(
    () => transicoes.find((r) => r.data_atual === data) ?? null,
    [transicoes, data],
  );
  const preliminar = preliminares.find(r => r.data === data);
  const patchesAtuais = resumo?.metodologia === "patches-retro-1";
  const areaP1 = numero(linha, patchesAtuais ? "total_km2" : "area_total_laea_km2") ?? preliminar?.area_p1_atributo_km2 ?? null;
  const areaP2 = numero(linha, patchesAtuais ? "p2_km2" : "p2_area_laea_km2") ?? preliminar?.area_p2_atributo_km2 ?? null;
  const dominancia = areaP1 !== null && areaP2 !== null && areaP1 > 0
    ? 100 * areaP2 / areaP1 : null;
  const patches = numero(linha, patchesAtuais ? "patches" : "numero_patches") ?? preliminar?.numero_patches ?? null;
  const duracao = duracaoObservada(resumo?.periodo_inicio, resumo?.periodo_fim);


  function escolherId(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const n = Number(buscaId.trim());
    if (!Number.isSafeInteger(n) || n <= 0) {
      setMensagem("Informe um ID inteiro positivo.");
      return;
    }
    setId(n);
    setMensagem("");
    setPainelAberto(false);
  }

  async function exportarGeoJSON() {
    if (id === null || !data) return;
    try {
      setMensagem("Preparando download das duas camadas...");
      const [a, b] = await Promise.all([
        obterCamada(id, data, "p1"),
        obterCamada(id, data, "p2"),
      ]);
      const geo: Colecao = {
        type: "FeatureCollection", features: [...a.features, ...b.features],
      };
      const url = URL.createObjectURL(new Blob(
        [JSON.stringify(geo)], { type: "application/geo+json" },
      ));
      const link = document.createElement("a");
      link.href = url;
      link.download = "BurnGeoFlow_" + id + "_" + data + "_P1_P2.geojson";
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 5000);
      setMensagem("GeoJSON preparado.");
    } catch (erro) {
      setMensagem("Falha no download: " + textoErro(erro));
    }
  }

  const aoConcluirJob = useCallback((incendio: number) => {
    if (idAtual.current === incendio) {
      cache.current.clear();
      setRevisao(n => n + 1);
    }
    setId(prev => prev ?? incendio);
    atualizarLista();
  }, [atualizarLista]);

  function abrirEvento(incendio: number) {
    cache.current.clear();
    setId(incendio);
    setRevisao(n => n+1);
    atualizarLista();
    navegar("atlas","geral");
  }

  const segmentoTR = useMemo(() => {
    if(!destaqueTR||!analise?.disponivel)return null;
    const segmento=analise.segmentos.find(r=>
      r.ponto===destaqueTR.ponto&&r.data_atual===destaqueTR.dataAtual);
    if(!segmento)return null;
    const p0=analise.pontos.find(r=>r.ponto===destaqueTR.ponto&&r.data===segmento.data_anterior);
    const p1=analise.pontos.find(r=>r.ponto===destaqueTR.ponto&&r.data===segmento.data_atual);
    if(!p0||!p1)return null;
    const a=[numero(p0,"longitude"),numero(p0,"latitude")];
    const b=[numero(p1,"longitude"),numero(p1,"latitude")];
    if([...a,...b].some(v=>v===null||!Number.isFinite(v)))return null;
    const coords=[a,b] as [[number,number],[number,number]];
    if(coords.some(([lon,lat])=>Math.abs(lon)>180||Math.abs(lat)>90))return null;
    return {
      coordenadas:coords,
      rotulo:(destaqueTR.ponto+" · "+segmento.data_anterior+" → "+segmento.data_atual),
    };
  },[destaqueTR,analise]);
  const abrirSegmento=(ponto:string,dataAtual:string)=>{
    const existe=analise?.segmentos.some(s=>s.ponto===ponto&&s.data_atual===dataAtual);
    if(!existe){setMensagem("Segmento geográfico indisponível para esta transição.");return;}
    setDestaqueTR({ponto,dataAtual});
    setData(dataAtual);
    navegar("atlas","geral");
    setMapaAtivo(true);
  };
  const existeErro = Boolean(erroEvento);
  const navegaPara = (passo: number) => {
    if (!resumo) return;
    setData(resumo.datas[Math.max(0, Math.min(
      resumo.datas.length-1, indice + passo,
    ))]);
  };

  return (
    <div className="application">
      <header className="global-header">
        <a className="brand" href="/apresentacao/" aria-label="BurnGeoFlow — página inicial" title="Voltar à página inicial" style={{textDecoration:"none", color:"inherit", cursor:"pointer"}}>
          <span className="brand-icon" aria-hidden="true">
            <svg viewBox="0 0 58 58" fill="none" focusable="false">
              <path d="M8 31c7-15 15-2 24-14 7-9 12-4 18-12" />
              <path d="M6 42c8-16 18-7 27-19 6-8 12-4 19-11" />
              <path d="M6 53c9-15 20-9 28-20 6-7 11-6 18-12" />
              <circle cx="37" cy="14" r="3" />
            </svg>
          </span>
          <div className="brand-copy">
            <strong>Burn<span>Geo</span>Flow</strong>
            <small>ATLAS DE ÁREAS QUEIMADAS</small>
          </div>
        </a>
        <div className="header-context">
          <span>ANÁLISE DE INCÊNDIOS</span>
          <strong>MAPAS E INDICADORES</strong>
        </div>
        <div className="header-actions">
          <span className={"connection " + (existeErro ? "connection-error" : "")}>
            <i /> {buscando ? "Conectando" : existeErro ? "API indisponível" : "Servidor local"}
          </span>
          <button className="mobile-menu icon-btn" type="button"
            aria-label={painelAberto ? "Fechar menu" : "Abrir menu"}
            onClick={() => setPainelAberto(v => !v)}>
            {painelAberto ? <X size={21}/> : <Menu size={21}/>}
          </button>
        </div>
      </header>

      <div className="page-layout">
        <aside className={"sidebar atlas-rail " + (painelAberto ? "sidebar-open" : "")} aria-label="Navegação do BurnGeoFlow">
          <nav className="atlas-rail-links" aria-label="Módulos"
            onClick={e => {
              if (e.target instanceof Element && e.target.closest("button")) {
                requestAnimationFrame(() => tituloModulo.current?.focus({preventScroll:true}));
              }
            }}>
            <button type="button" title="Visão geral" aria-label="Visão geral"
              aria-current={vista==="atlas"&&aba==="geral"?"page":undefined}
              className={vista==="atlas"&&aba==="geral"?"rail-active":""}
              onClick={()=>navegar("atlas","geral")}><LayoutDashboard size={21}/><span>Visão geral</span></button>
            <div className="rail-category" aria-hidden="true"><span>ANÁLISES</span></div>
            {ABAS.filter(item=>item.id!=="geral").map((item,index)=>{
              const Icon=[ChartColumn,Flame,Waypoints,Compass,Shapes][index];
              return <button key={item.id} type="button" title={item.label} aria-label={item.label}
                aria-current={vista==="atlas"&&aba===item.id?"page":undefined}
                className={vista==="atlas"&&aba===item.id?"rail-active":""}
                onClick={()=>navegar("atlas",item.id)}>
                <Icon size={20}/><span>{item.label}</span>
              </button>;
            })}
            <div className="rail-category" aria-hidden="true"><span>PLATAFORMA</span></div>
            <button type="button" title="Explorar incêndios" aria-label="Explorar incêndios"
              aria-current={vista==="catalogo"?"page":undefined}
              className={vista==="catalogo"?"rail-active":""}
              onClick={()=>navegar("catalogo")}><ListFilter size={21}/><span>Explorar incêndios</span></button>
            <button type="button" title="Processamento" aria-label="Processamento"
              aria-current={vista==="jobs"?"page":undefined}
              className={vista==="jobs"?"rail-active":""}
              onClick={()=>navegar("jobs")}>
              <Database size={21}/><span>Processamento {jobAtivo?"●":""}</span>
              {jobAtivo&&<i className="rail-running" aria-label="Execução ativa"/>}
            </button>
            <a href="/apresentacao/" title="Página inicial" aria-label="Página inicial">
              <Flame size={20}/><span>Apresentação</span>
            </a>
          </nav>
        </aside>

        {painelAberto && <button className="sidebar-scrim"
          aria-label="Fechar menu" onClick={() => setPainelAberto(false)}/>}

        <main className="main-content">
          <div className="workspace-heading">
            <div className="workspace-copy">
              <h1 ref={tituloModulo} tabIndex={-1}>{vista==="catalogo"?"Catálogo GlobFire":vista==="jobs"?"Processamento de eventos":"Explorador de incêndios"}</h1>
            </div>
            <div className="workspace-actions">
              <span className="workspace-stamp">GLOBFIRE V2 <b>·</b> DADOS HISTÓRICOS</span>
              <button className="secondary-button" type="button"
                aria-label="Atualizar lista de eventos"
                onClick={() => {cache.current.clear();setRevisao(n=>n+1);atualizarLista();}}><RefreshCw size={16}/> Atualizar</button>
            </div>
          </div>

          <div className="workspace-module" hidden={vista!=="catalogo"}>
            <p className="module-description">Descubra IDs por região, período e registros sem executar o processamento geométrico.</p>
            <CatalogoPanel abertoInicial />
          </div>
          <div id="processamento" className="workspace-module" hidden={vista!=="jobs"}>
            <p className="module-description">Processe os IDs em fila; abra o evento no Atlas ou baixe os patches para o QGIS.</p>
            <JobsPanel eventoId={id} onConcluiu={aoConcluirJob} onAbrirEvento={abrirEvento} abertoInicial onStatusAtivo={aoStatusJob}/>
          </div>
          {vista==="atlas" && <>
          
          <section className="atlas-event-toolbar" aria-label="Gerenciamento do incêndio">
            <div className="atlas-event-current">
              <label htmlFor="event-select" className="form-label">Incêndio ativo</label>
              <select id="event-select" className="field" value={id ?? ""}
                onChange={e => {
                  const n = Number(e.target.value);
                  if (n > 0) { setId(n); setMensagem(""); }
                }}>
                {id === null && <option value="">Selecione um evento local</option>}
                {id !== null && !lista.some(v => v.id_incendio === id) &&
                  <option value={id}>ID {id} (não listado)</option>}
                {lista.map(v => <option key={v.id_incendio} value={v.id_incendio}>
                  Evento {v.id_incendio}
                </option>)}
              </select>
            </div>
            <form className="find-event" onSubmit={escolherId}>
              <label htmlFor="event-id" className="form-label">Consultar outro ID</label>
              <div className="inline-field">
                <input id="event-id" className="field" type="text"
                  inputMode="numeric" placeholder="Digite um ID"
                  value={buscaId} onChange={e => setBuscaId(e.target.value)}/>
                <button type="submit" className="field-action"
                  aria-label="Consultar ID"><Search size={17}/></button>
              </div>
            </form>
          </section>

          {mensagem && <div className="message-box" role="status">
            <span>{mensagem}</span><button aria-label="Fechar mensagem"
              onClick={()=>setMensagem("")}><X size={15}/></button>
          </div>}
          {erroEvento && <div className="error-panel" role="alert">
            <AlertCircle size={22}/>
            <div><strong>Dados indisponíveis</strong><p>{erroEvento}</p></div>
          </div>}
          {carregandoEvento && <div className="loading-inline" aria-live="polite">
            <LoaderCircle size={19} className="spin"/> Carregando evento e séries temporais...
          </div>}
          {!resumo && !carregandoEvento && !erroEvento && (
            <div className="empty-state">
              <Database size={32}/>
              <h2>Nenhum incêndio selecionado</h2>
              <p>Selecione um evento já processado ou informe um ID local.</p>
            </div>
          )}

          {resumo && id !== null && resumo.id_incendio === id && (
            <>
              <div className="section-title-row">
                <div className="event-identifier">
                  <span className="event-dot"/>
                  <strong>Evento {id}</strong>
                  <span className="date-label">· {data ? nomeDia(data) : "..."}</span>
                </div>
                <span className="period-label">
                  {resumo.total_datas} observações · {resumo.periodo_inicio} a {resumo.periodo_fim}
                </span>
              </div>

              {!patchesAtuais && <div className="patch-context patch-context-legacy">Produto histórico: não corresponde à metodologia atual.</div>}
              {patchesAtuais && <p className="muted">Metodologia: {resumo.metodologia} · Indicadores: {resumo.versao_indicadores ?? "indisponíveis"}</p>}
              {resumo.status_cientifico === "indicadores_calculados_revisao" && <div role="status" className="map-warning">{resumo.observacao}</div>}
              {resumo.status_cientifico === "falha_indicadores" && <div role="alert" className="map-warning">{resumo.observacao} · Geometrias e áreas da exportação continuam disponíveis.</div>}
              {!resumo.tem_series && <div role="status" className="map-warning">Análise científica ainda indisponível. Valores preliminares dos atributos GeoJSON (não LAEA). {Object.entries(etapasParciais).map(([k,v])=>k+": "+v).join(" · ")}</div>}
              <div className="kpi-grid">
                <Kpi rotulo="Área acumulada (P1)"
                  valor={formatarNumero(areaP1) + (areaP1 !== null ? " km²" : "")}
                  detalhe="Cobertura espacial do evento" classe="kpi-accent"/>
                <Kpi rotulo="Região móvel (P2)"
                  valor={formatarNumero(areaP2) + (areaP2 !== null ? " km²" : "")}
                  detalhe="Componente rastreado"/>
                <Kpi rotulo="Participação P2 / P1"
                  valor={formatarNumero(dominancia,1) + (dominancia !== null ? "%" : "")}
                  detalhe="Na data selecionada"/>
                <Kpi rotulo="Componentes P1"
                  valor={formatarNumero(patches,0)}
                  detalhe="Patches desta observação"/>
                <Kpi rotulo="Duração do evento"
                  valor={duracao === null ? "N/D" : formatarNumero(duracao,0) + (duracao === 1 ? " dia" : " dias")}
                  detalhe="Da primeira à última data observada"/>
              </div>

              <nav className="analysis-tab-list" role="tablist" aria-label="Seções do estudo">
                {ABAS.map(item => <button key={item.id} type="button" role="tab"
                  id={"aba-" + item.id} aria-controls={"painel-" + item.id}
                  aria-selected={aba === item.id}
                  className={"analysis-tab " + (aba === item.id ? "analysis-tab-active" : "")}
                  onClick={() => navegar("atlas",item.id)}>{item.label}</button>)}
                {resumo.tem_series && <a className="analysis-tab-export"
                  href={urlSerieCSV(id)} download>
                  <ArrowDownToLine size={15}/> CSV temporal
                </a>}
              </nav>
              <div role="tabpanel" className="analysis-tab-panel"
                id={"painel-" + aba} aria-labelledby={"aba-" + aba}>
              {aba === "geral" && <>
              <PipelineStatusPanel key={id + ":" + (resumo.exportacao_id ?? "historico")} incendio={id}/>
              <div className="atlas-overview-grid">
                <div className="atlas-overview-primary">
              <section className="panel map-panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">ÁREAS QUEIMADAS</span>
                    <h2>Mapa temporal do evento</h2>
                  </div>
                  <span className="panel-date">{data ? nomeDia(data) : ""}</span>
                </div>
                {erroMapa && <div className="map-warning" role="alert">
                  <AlertCircle size={18}/>{erroMapa}
                </div>}
                {!mapaAtivo ? <div className="map-deferred">
                  <Layers size={34}/>
                  <h3>Mapa interativo sob demanda</h3>
                  <p>Os indicadores já estão disponíveis. Abra o mapa apenas quando precisar
                    explorar a geometria, evitando carregar WebGL e polígonos
                    durante a inicialização.</p>
                  <button type="button" className="map-launch"
                    onClick={() => setMapaAtivo(true)}>
                    <Layers size={17}/> Abrir mapa do evento
                  </button>
                </div> : <>
                  {carregandoMapa && <div className="map-loader" aria-live="polite">
                    <LoaderCircle className="spin" size={18}/> Atualizando geometrias...
                  </div>}
                  <Suspense fallback={<div className="map-deferred" role="status">
                    <LoaderCircle className="spin" size={24}/>
                    <p>Carregando módulo cartográfico...</p>
                  </div>}>
                    <MapPanel id={id} data={data} p1={p1} p2={p2}
                      mostrarP1={p1Ativo} mostrarP2={p2Ativo}
                      mapaBase={mapaBase} destaque={segmentoTR}/>
                  </Suspense>
                </>}
                {patchesAtuais && !linha?.p2_km2 && <p className="muted">P2 ainda não existe nesta data: a linhagem começa em {resumo.inicio_p2}.</p>}
                <div className="map-footer">
                  <p>Geometrias originais em EPSG:4326. Contatos e incrementos não representam frentes ativas do fogo.</p>
                  {segmentoTR&&<button type="button" className="secondary-button compact"
                    onClick={()=>setDestaqueTR(null)}>Limpar destaque TR</button>}
                  {mapaAtivo && <button type="button"
                    className="secondary-button compact"
                    onClick={() => { setMapaAtivo(false); setP1(null); setP2(null); }}
                  >Fechar mapa e liberar memória</button>}
                  <button type="button" onClick={exportarGeoJSON}
                    disabled={!data} className="secondary-button compact">
                    <ArrowDownToLine size={15}/> Exportar GeoJSON
                  </button>
                </div>
              </section>

              {transicao && <div className="transitions-grid">
                <div className="transition-card">
                  <span>Área nova nesta transição</span>
                  <strong>{formatarNumero(numero(transicao,"area_nova_evento_km2"),3)} km²</strong>
                </div>
                <div className="transition-card">
                  <span>Incorporação prequeimada pelo P2</span>
                  <strong>{formatarNumero(numero(transicao,"p2_incremento_ja_queimado_km2"),3)} km²</strong>
                </div>
                <div className="transition-card">
                  <span>Convergências geométricas</span>
                  <strong>{formatarNumero(numero(transicao,"eventos_convergencia"),0)}</strong>
                </div>
                {numero(transicao, "dias_intervalo") !== 1 &&
                  <div className="transition-alert">Intervalo entre observações maior que um dia.</div>}
              </div>}

              <section className="panel details-panel">
                <div className="panel-heading">
                  <div>
                    <span className="eyebrow">COMPONENTES</span>
                    <h2>Patches da data selecionada</h2>
                  </div>
                  <span className="subtle-pill">
                    {p1?.features.length ?? 0} feições carregadas
                  </span>
                </div>
                {p1Ativo && p1?.features.length ? (
                  <div className="table-scroll"><table>
                    <thead><tr><th>Rank</th><th>Data</th><th>{patchesAtuais ? "Área WGS84" : "Área GEE"}</th></tr></thead>
                    <tbody>{p1.features.slice().sort(
                      (a,b)=>Number(a.properties.rank ?? 0)-Number(b.properties.rank ?? 0)
                    ).slice(0,100).map((f,i)=><tr key={i}>
                      <td>#{f.properties.rank ?? "?"}</td>
                      <td>{f.properties.data ?? data}</td>
                      <td>{formatarNumero(Number(f.properties.area_km2 ?? 0),3)} km²</td>
                    </tr>)}</tbody>
                  </table></div>
                ) : <p className="muted">Habilite P1 para consultar os componentes.</p>}
                {(p1?.features.length ?? 0) > 100 && <p className="muted">
                  Exibindo os primeiros 100 patches. Exporte o GeoJSON para consultar todos.
                </p>}
              </section>

              <div className="audit-banner">
                {resumo.validacao_externa_concluida
                  ? <CheckCircle2 size={19}/>
                  : <AlertCircle size={19}/>}
                <div>
                  <strong>Auditoria: {resumo.status_cientifico.replaceAll("_", " ")}</strong>
                  <p>{resumo.validacao_externa_concluida
                    ? "Relatório aponta validação externa concluída."
                    : "Dados processados, sem validação externa comprovada."}
                    {resumo.dias_sobreposicao_p1_pendentes.length > 0 &&
                      " Sobreposição P1 pendente: " +
                        resumo.dias_sobreposicao_p1_pendentes.join(", ") + "."}
                  </p>
                </div>
              </div>
                </div>
                <aside className="atlas-floating-controls" aria-label="Gerenciar tempo e camadas">
          <div className="sidebar-group">
            <div className="section-heading">
              <span>NAVEGAÇÃO TEMPORAL</span>
              <Activity size={15}/>
            </div>
            <div className="selected-day">
              <span>DATA SELECIONADA</span>
              <strong>{data ? nomeDia(data) : "Sem data"}</strong>
              <small>{resumo ? (indice+1) + " de " + resumo.total_datas + " observações" : "Selecione um evento"}</small>
            </div>
            <label className="form-label" htmlFor="date-range">Linha do tempo</label>
            <input id="date-range" className="date-slider" type="range"
              min={0} max={Math.max(0,(resumo?.datas.length ?? 1)-1)}
              value={Math.max(0,indice)} disabled={!resumo?.datas.length}
              onChange={e => { setData(resumo?.datas[Number(e.target.value)] ?? ""); setTocando(false); }}/>
            <div className="range-labels">
              <span>{resumo?.periodo_inicio?.slice(5) ?? "..."}</span>
              <span>{resumo?.periodo_fim?.slice(5) ?? "..."}</span>
            </div>
            <div className="transport-controls">
              <button type="button" className="square-btn" aria-label="Data anterior"
                onClick={() => { navegaPara(-1); setTocando(false); }}
                disabled={indice <= 0}><ChevronLeft size={18}/></button>
              <button type="button" className="play-btn"
                disabled={!resumo?.datas.length || indice === (resumo?.datas.length ?? 0)-1}
                onClick={() => setTocando(v => !v)}>
                {tocando ? <Pause size={16}/> : <Play size={16}/>}
                {tocando ? "Pausar" : "Reproduzir"}
              </button>
              <button type="button" className="square-btn" aria-label="Próxima data"
                disabled={!resumo || indice >= resumo.datas.length-1}
                onClick={() => { navegaPara(1); setTocando(false); }}>
                <ChevronRight size={18}/>
              </button>
            </div>
            <label className="form-label" htmlFor="playback-speed" style={{display:"block", marginTop:16}}>Velocidade de reprodução</label>
            <select id="playback-speed" className="field" style={{width:"100%"}} value={velocidade} onChange={e => setVelocidade(Number(e.target.value))}>
              <option value={0.5}>0,5× · lenta</option>
              <option value={1}>1× · normal</option>
              <option value={2}>2× · rápida</option>
              <option value={4}>4× · muito rápida</option>
              <option value={8}>8× · máxima</option>
            </select>
          </div>

          <div className="sidebar-group">
            <div className="section-heading"><span>CAMADAS</span><Layers size={15}/></div>
            <label className="layer-toggle">
              <span><i className="swatch swatch-p1"/> P1 · Componentes</span>
              <input type="checkbox" checked={p1Ativo}
                onChange={e=>setP1Ativo(e.target.checked)}/>
            </label>
            <label className="layer-toggle">
              <span><i className="swatch swatch-p2"/> P2 · Região móvel</span>
              <input type="checkbox" checked={p2Ativo}
                onChange={e=>setP2Ativo(e.target.checked)}/>
            </label>
            <label className="layer-toggle">
              <span>Mapa-base OSM</span>
              <input type="checkbox" checked={mapaBase}
                onChange={e=>setMapaBase(e.target.checked)}/>
            </label>
          </div>

          <div className="sidebar-group sidebar-note">
            <strong>Processar outro incêndio?</strong>
            <p>Use o painel de processamento para consultar o Earth Engine,
              reutilizar o cache e baixar os patches P1/P2 para o QGIS.</p>
            <a className="text-button" href="#processamento"
              onClick={e => {e.preventDefault();navegar("jobs");}}>Ir para processamento</a>
          </div>

                </aside>
              </div>
              </>}
              {aba !== "geral" && (patchesAtuais && (aba === "paisagem" || aba === "expansao" || aba === "forma") ?
                <PatchPanels aba={aba} serie={serie} resumo={resumo} dia={data} selecionarData={setData} transicoes={transicoes}
                  analise={analise} carregandoAnalise={carregandoAnalise} erroAnalise={erroAnalise}/> :
                <ScientificPanels key={id + ":" + revisao}
                aba={aba} serie={serie} transicoes={transicoes}
                dia={data} selecionarData={setData}
                mostrarSegmento={abrirSegmento}
                analise={analise} carregando={carregandoAnalise}
                erro={erroAnalise}/>)}
              </div>
            </>
          )}
          </>}
          <footer className="footer">
            <span>BurnGeoFlow / Atlas cartográfico · Não representa monitoramento de fogo ativo</span>
            <span>Armazenamento local · GEE GlobFire v2</span>
          </footer>
        </main>
      </div>
    </div>
  );
}
