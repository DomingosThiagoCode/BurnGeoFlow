import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowDown, ArrowLeft, ArrowRight, ExternalLink, Pause, Play, SkipForward } from "lucide-react";
import "./story.css";

type Ponto = [number, number];
type NomeTR = "centroide" | "norte" | "sul" | "leste" | "oeste";
type Quadro = {
  date: string;
  area_km2: number;
  p2_km2: number | null;
  componentes: number;
  rank_p2: number | null;
  p1: string;
  p2: string;
  igt: string;
  tr: Partial<Record<NomeTR, Ponto>>;
};
type Estudo = {
  id: number;
  source: string;
  metodologia: string;
  versao_indicadores: string;
  validacao_externa: boolean;
  bbox_wgs84: [number, number, number, number];
  viewBox: [number, number, number, number];
  frames: Quadro[];
};
type Cena = {
  label: string;
  title: string;
  text: string;
  detail: string;
};

const CENAS: Cena[] = [
  {
    label: "01 / TERRITÓRIO",
    title: "O território não permanece imóvel.",
    text: "O Pantanal guarda marcas que se transformam ao longo do tempo. A cartografia permite observar essas mudanças, sem confundir o registro orbital com o fogo em atividade.",
    detail: "Pantanal brasileiro · 2020",
  },
  {
    label: "02 / PRIMEIRO REGISTRO",
    title: "Toda mudança deixa uma geometria.",
    text: "Em 9 de agosto, o satélite registrou duas manchas separadas. Juntas, elas ocupavam cerca de 1,9 km².",
    detail: "09 de agosto de 2020 · primeira observação",
  },
  {
    label: "03 / EVOLUÇÃO",
    title: "O mapa cresce com o tempo.",
    text: "Role para atravessar 57 observações reais. Novas manchas aparecem, componentes se ampliam e áreas inicialmente separadas podem passar a se conectar.",
    detail: "Cada quadro corresponde a uma data observada",
  },
  {
    label: "04 / P1",
    title: "Um incêndio. Diferentes componentes.",
    text: "Em 3 de setembro, a área queimada acumulada estava dividida em 16 componentes. O P1 reúne todos eles, inclusive as pequenas manchas isoladas.",
    detail: "P1 · evento completo",
  },
  {
    label: "05 / P2",
    title: "Uma região acompanhada ao longo do tempo.",
    text: "Na mesma data, o verde destaca o P2. Partimos do maior componente final e voltamos no tempo, escolhendo a cada passo o ancestral com maior área em comum.",
    detail: "P2 · linhagem retrospectiva",
  },
  {
    label: "06 / TRAJETÓRIAS",
    title: "A forma muda. As posições também.",
    text: "Centroide e extremos norte, sul, leste e oeste formam cinco trajetórias representativas. Elas descrevem a geometria, não o caminho percorrido por uma partícula de fogo.",
    detail: "TR · cinco descritores espaciais",
  },
  {
    label: "07 / INCREMENTOS",
    title: "Nem todo crescimento significa fogo novo.",
    text: "Os incrementos geométricos temporais revelam alterações na região rastreada. Parte do crescimento pode decorrer da incorporação de áreas que já estavam queimadas.",
    detail: "IGT · diferenças entre observações",
  },
  {
    label: "08 / PLATAFORMA",
    title: "Da paisagem aos indicadores.",
    text: "O BurnGeoFlow transforma esses dados em mapas temporais, gráficos, trajetórias e análises de paisagem. Uma ferramenta para explorar evidências, hipóteses e limites.",
    detail: "Explore o atlas científico completo",
  },
];
const NOMES: { id: NomeTR; label: string; color: string }[] = [
  { id: "centroide", label: "Centroide", color: "#f8f3dd" },
  { id: "norte", label: "Norte", color: "#eaca89" },
  { id: "sul", label: "Sul", color: "#90c9b6" },
  { id: "leste", label: "Leste", color: "#f08a68" },
  { id: "oeste", label: "Oeste", color: "#b4a3d8" },
];
const limitar = (n: number, min: number, max: number) => Math.max(min, Math.min(max, n));
const porExtenso = (d: string) => {
  if (!d) return "Carregando";
  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(d + "T12:00:00Z"));
};
const numero = (n: number) => n.toLocaleString("pt-BR", { maximumFractionDigits: 1 });

function trilha(frames: Quadro[], fim: number, nome: NomeTR): string {
  const pontos = frames.slice(0, fim + 1).map(f => f.tr[nome]).filter((p): p is Ponto => Boolean(p));
  return pontos.map((p, i) => (i === 0 ? "M" : "L") + p[0] + "," + p[1]).join(" ");
}

function Relogio({ data, indice, total }: { data: string; indice: number; total: number }) {
  return <div className="story-clock" aria-live="off">
    <span>OBSERVAÇÃO / {String(indice + 1).padStart(2, "0")} DE {total}</span>
    <strong>{porExtenso(data)}</strong>
  </div>;
}

export default function StoryPage() {
  const raiz = useRef<HTMLElement>(null);
  const [estudo, setEstudo] = useState<Estudo | null>(null);
  const [erro, setErro] = useState(false);
  const [etapa, setEtapa] = useState(0);
  const [autoplay, setAutoplay] = useState(false);
  const [quadroPlay, setQuadroPlay] = useState<number | null>(null);
  const [reduzirMovimento, setReduzirMovimento] = useState(false);

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const atualizar = () => setReduzirMovimento(media.matches);
    atualizar();
    media.addEventListener("change", atualizar);
    return () => media.removeEventListener("change", atualizar);
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    fetch("/story/24340828.json", { signal: ctrl.signal })
      .then(res => { if (!res.ok) throw new Error("Falha na leitura"); return res.json() as Promise<Estudo>; })
      .then(dados => {
        if (dados.id !== 24340828 || !Array.isArray(dados.frames) || dados.frames.length !== 57 ||
            !dados.frames.some(f => f.date === "2020-09-03" && f.componentes === 16) ||
            dados.metodologia !== "patches-retro-1" || dados.versao_indicadores !== "indicadores-retro-3")
          throw new Error("Versão narrativa incompatível");
        setEstudo(dados);
      })
      .catch(e => { if (e instanceof Error && e.name !== "AbortError") setErro(true); });
    return () => ctrl.abort();
  }, []);

  useEffect(() => {
    let raf = 0;
    const medir = () => {
      raf = 0;
      const el = raiz.current;
      if (!el) return;
      const passos = el.querySelectorAll<HTMLElement>(".story-step");
      const mapa = el.querySelector<HTMLElement>(".story-visual");
      const pontoDeLeitura = window.matchMedia("(max-width: 720px)").matches
        ? (mapa?.getBoundingClientRect().height ?? 0) + 1
        : 1;
      let valor = 0;
      for (const [i, passo] of passos.entries()) {
        const caixa = passo.getBoundingClientRect();
        if (caixa.top > pontoDeLeitura) break;
        valor = i + limitar((pontoDeLeitura - caixa.top) / caixa.height, 0, 0.999);
      }
      setEtapa(v => Math.abs(v - valor) < 0.008 ? v : valor);
    };
    const aoScroll = () => { if (!raf) raf = requestAnimationFrame(medir); };
    medir();
    const retomarRolagem = () => {
      setAutoplay(false);
      setQuadroPlay(null);
      aoScroll();
    };
    window.addEventListener("scroll", retomarRolagem, { passive: true });
    window.addEventListener("resize", aoScroll);
    return () => {
      window.removeEventListener("scroll", retomarRolagem);
      window.removeEventListener("resize", aoScroll);
      if (raf) cancelAnimationFrame(raf);
    };
  }, []);

  useEffect(() => {
    if (!autoplay || !estudo || reduzirMovimento) return;
    const timer = window.setInterval(() => {
      setQuadroPlay(v => {
        return v === null ? null : Math.min(v + 1, estudo.frames.length - 1);
      });
    }, 190);
    return () => window.clearInterval(timer);
  }, [autoplay, estudo, reduzirMovimento]);

  useEffect(() => {
    if (reduzirMovimento || (quadroPlay !== null && quadroPlay === (estudo?.frames.length ?? 0) - 1)) {
      setAutoplay(false);
    }
  }, [quadroPlay, estudo, reduzirMovimento]);

  const cena = limitar(Math.floor(etapa), 0, CENAS.length - 1);
  const fracao = etapa - Math.floor(etapa);
  const n = estudo?.frames.length ?? 57;
  const comparacao = useMemo(() => {
    const dia = estudo?.frames.findIndex(f => f.date === "2020-09-03") ?? -1;
    return dia < 0 ? 0 : dia;
  }, [estudo]);
  const indiceScroll = cena < 2 ? 0 : cena === 2 ? Math.round(fracao * (n - 1))
    : cena === 3 || cena === 4 ? comparacao
    : cena === 5 ? Math.round(comparacao + fracao * (n - 1 - comparacao))
    : cena === 6 ? Math.round((n - 1) * (0.40 + 0.60 * fracao)) : n - 1;
  const indice = limitar(quadroPlay ?? indiceScroll, 0, n - 1);
  const preludio = cena === 0 && quadroPlay === null;
  const atual = preludio ? undefined : estudo?.frames[indice];
  const destacarP2 = cena === 4 || cena === 5 || cena === 6;
  const mostrarTr = cena === 5;
  const mostrarIgt = cena === 6;
  const viewBox = estudo?.viewBox.join(" ") ?? "0 0 1000 760";

  const linhas = useMemo(() => mostrarTr && estudo
    ? NOMES.map(item => ({ ...item, d: trilha(estudo.frames, indice, item.id), pos: atual?.tr[item.id] }))
    : [], [estudo, atual, indice, mostrarTr]);

  const irCena = (indiceCena: number) => {
    const alvo = raiz.current?.querySelectorAll<HTMLElement>(".story-step")[limitar(indiceCena, 0, CENAS.length - 1)];
    alvo?.scrollIntoView({ behavior: reduzirMovimento ? "auto" : "smooth", block: "start" });
    setAutoplay(false);
    setQuadroPlay(null);
  };
  const reproduzir = () => {
    if (autoplay) setAutoplay(false);
    else {
      setQuadroPlay(indice >= n - 1 ? 0 : indice);
      setAutoplay(true);
    }
  };

  return <div className="story-page">
    <a href="#conteudo" className="story-skip">Pular para o conteúdo</a>
    <header className="story-header">
      <a className="story-logo" href="/" aria-label="BurnGeoFlow, voltar ao atlas">
        <img src="/atlas-mark.svg" alt="" /><span>Burn<span>Geo</span>Flow</span>
      </a>
      <span className="story-header-sub">ATLAS / TERRITÓRIO / TEMPO</span>
      <nav aria-label="Navegação principal">
        <a href="#metodo">Método</a>
        <a href="#fontes">Dados e limites</a>
        <a className="story-header-link" href="/">Abrir atlas <ArrowRight size={15}/></a>
      </nav>
    </header>

    <main id="conteudo">
      <section className="story-layout" ref={raiz} aria-label="Narrativa cartográfica interativa">
        <aside className={"story-visual scene-" + cena} aria-label="Mapa temporal do estudo de caso">
          <div className="story-map-top">
            <div className="story-map-id"><span className="story-map-dot"/> PANTANAL / BRASIL</div>
            <span className="story-scene-status" aria-live="polite">{CENAS[cena].label}</span>
          </div>
          <div className="story-map-plate">
            <svg viewBox={viewBox} role="img" aria-label={atual
              ? "Geometrias cartográficas observadas em " + atual.date
              : "Referência cartográfica do Pantanal"}>
              <defs>
                <pattern id="story-grid" width="50" height="50" patternUnits="userSpaceOnUse">
                  <path d="M 50 0 L 0 0 0 50" fill="none" stroke="#e5eadc" strokeWidth=".55" opacity=".20" />
                </pattern>
                <pattern id="story-grid-major" width="250" height="250" patternUnits="userSpaceOnUse">
                  <path d="M 250 0 L 0 0 0 250" fill="none" stroke="#d7dfcc" strokeWidth="1" opacity=".24" />
                </pattern>
              </defs>
              <rect width="1000" height="760" fill="#1b3530"/>
              <rect width="1000" height="760" fill="url(#story-grid)"/>
              <rect width="1000" height="760" fill="url(#story-grid-major)"/>
              <path d="M50 50h42m-42 0v42 M950 50h-42m42 0v42 M50 710h42m-42 0v-42 M950 710h-42m42 0v-42"
                fill="none" stroke="#b3c6b3" strokeWidth="1.5" opacity=".6"/>
              {atual && <>
                <path className="story-p1" d={atual.p1} fillRule="evenodd"
                  fill="#bd6b52" fillOpacity={destacarP2 ? 0.20 : 0.67}
                  stroke="#d9987d" strokeWidth={destacarP2 ? 0.65 : 1.3} vectorEffect="non-scaling-stroke"/>
                {destacarP2 && <path className="story-p2" d={atual.p2} fillRule="evenodd"
                  fill="#3c9e91" fillOpacity={0.74} stroke="#9dddd0" strokeWidth="1.7" vectorEffect="non-scaling-stroke"/>}
                {mostrarIgt && <path className="story-igt" d={atual.igt} fillRule="evenodd"
                  fill="#f6d18d" fillOpacity=".91" stroke="#fff0bc" strokeWidth="1.1" vectorEffect="non-scaling-stroke"/>}
                {linhas.map(l => <g key={l.id}>
                  <path d={l.d} fill="none" stroke={l.color} strokeWidth={l.id === "centroide" ? 2.7 : 1.6}
                    strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke"/>
                  {l.pos && <circle cx={l.pos[0]} cy={l.pos[1]} r="4" fill={l.color} stroke="#162e2a" strokeWidth="1.5"/>}
                </g>)}
              </>}
              {preludio && <g className="story-prelude" fill="none" stroke="#a7bcae" opacity=".65">
                <circle cx="505" cy="378" r="105" strokeWidth="1"/>
                <circle cx="505" cy="378" r="34" strokeWidth=".8"/>
                <path d="M505 245v266 M373 378h264" strokeWidth=".85" strokeDasharray="4 9"/>
                <circle cx="505" cy="378" r="3" fill="#c6d4bf" stroke="none"/>
              </g>}
            </svg>
            <div className="story-map-coordinate">GEOMETRIA OBSERVADA / LAEA LOCAL · SVG</div>
          </div>
          <div className="story-map-bottom">
            <div className="story-map-readout">
              {preludio
                ? <div className="story-clock"><span>ESTUDO DE CASO · 24340828</span><strong>Pantanal, 2020</strong></div>
                : <Relogio data={atual?.date ?? ""} indice={indice} total={n}/>}
              {atual && <div className="story-stats">
                <div><span>ÁREA P1</span><strong>{numero(atual.area_km2)} km²</strong></div>
                <div><span>COMPONENTES</span><strong>{atual.componentes}</strong></div>
                {destacarP2 && <div><span>ÁREA P2</span><strong>{atual.p2_km2 === null ? "N/D" : numero(atual.p2_km2) + " km²"}</strong></div>}
              </div>}
            </div>
            <div className="story-timeline"><div style={{ width: (atual ? (indice + 1) / n * 100 : 0) + "%" }} /></div>
            <div className="story-map-controls">
              <div className="story-legend">
                {mostrarTr ? NOMES.map(item => <span key={item.id}><i style={{ background: item.color }}/>{item.label}</span>)
                  : <><span><i className="legend-p1"/>P1 · componentes</span>
                    {destacarP2 && <span><i className="legend-p2"/>P2 · rastreada</span>}
                    {mostrarIgt && <span><i className="legend-igt"/>IGT</span>}</>}
              </div>
              <div className="story-buttons">
                <button type="button" aria-label="Cena anterior" title="Cena anterior"
                  disabled={cena===0} onClick={()=>irCena(cena-1)}>
                  <ArrowLeft size={16}/>
                </button>
                <button type="button" aria-label="Próxima cena" title="Próxima cena"
                  disabled={cena===CENAS.length-1} onClick={()=>irCena(cena+1)}>
                  <ArrowRight size={16}/>
                </button>
                <button type="button" disabled={!estudo || reduzirMovimento} onClick={reproduzir}
                  aria-label={autoplay ? "Pausar reprodução temporal" : "Reproduzir observações"} title="Reproduzir ou pausar observações">
                  {autoplay ? <Pause size={16}/> : <Play size={16}/>}
                </button>
                <button type="button" onClick={() => irCena(CENAS.length - 1)} title="Pular narrativa" aria-label="Pular narrativa"><SkipForward size={16}/></button>
              </div>
            </div>
          </div>
          {erro && <div role="alert" className="story-map-error">Os dados de visualização não puderam ser carregados. O atlas científico continua disponível.</div>}
          {!estudo && !erro && <div className="story-map-loading" role="status">Preparando observações cartográficas...</div>}
          <p className="story-map-disclaimer">Áreas queimadas mapeadas. Não representa a frente ativa do fogo.</p>
        </aside>
        <div className="story-steps">
          {CENAS.map((item, i) => <article key={item.label} className={"story-step" + (cena === i ? " is-current" : "")}
            id={i === 7 ? "story-final" : undefined} aria-label={item.label}>
            <div className="story-step-inner">
              <div className="story-overline">{item.label}</div>
              {i === 0 ? <h1>{item.title}</h1> : <h2>{item.title}</h2>}
              <p>{item.text}</p>
              <div className="story-detail">{item.detail}</div>
              {i === 0 && <div className="story-scroll-hint"><ArrowDown size={19}/> Role para acompanhar a transformação</div>}
              {i === 7 && <div className="story-cta-stack">
                <a className="story-cta" href="/">Explorar o BurnGeoFlow <ArrowRight size={19}/></a>
                <a className="story-source-inline" href="https://github.com/DomingosThiagoCode/BurnGeoFlow" target="_blank" rel="noreferrer">Ver código-fonte <ExternalLink size={14}/></a>
              </div>}
            </div>
          </article>)}
        </div>

      </section>

      <section className="story-explainer" id="metodo">
        <span className="story-section-index">CADERNO DE MÉTODO · 01</span>
        <div className="story-explainer-grid">
          <h2>Não basta saber <em>quanto</em> queimou.</h2>
          <div className="story-explainer-body">
            <p>Um único número de área não conta como os componentes surgiram, cresceram e se conectaram. O BurnGeoFlow reúne diferentes formas de observar essa mudança.</p>
            <div className="story-method-line"><span>01</span><strong>P1</strong><p>O conjunto dos componentes da área queimada acumulada em cada data.</p></div>
            <div className="story-method-line"><span>02</span><strong>P2</strong><p>O componente dominante final e seus ancestrais imediatos por sobreposição de área.</p></div>
            <div className="story-method-line"><span>03</span><strong>TR</strong><p>Centroide e quatro extremos cardeais como séries de posições representativas.</p></div>
            <div className="story-method-line"><span>04</span><strong>IGT</strong><p>Incrementos geométricos temporais, analisados sem confundi-los com toda a queima nova.</p></div>
          </div>
        </div>
      </section>

      <section className="story-provenance" id="fontes">
        <div>
          <span className="story-section-index">CADERNO DE CAMPO · 02</span>
          <h2>O que o mapa mostra.<br/><em>E o que ele não mostra.</em></h2>
        </div>
        <div className="story-source-text">
          <p>Os polígonos provêm do estudo histórico do evento 24340828, a partir do JRC/GWIS GlobFire v2, baseado no MODIS MCD64A1. A resolução do produto impõe limites à identificação de detalhes espaciais.</p>
          <p>A sequência animada mostra as observações disponíveis, sem criar datas intermediárias. As geometrias exibidas foram simplificadas apenas para esta visualização; os dados científicos originais permanecem preservados.</p>
          <p><strong>Versão dos quadros:</strong> P1/P2, TR e IGT usam patches-retro-1 e indicadores-retro-3, sobre a publicação atual do caso de desenvolvimento 24340828. A demonstração não equivale à homologação científica independente.</p>
          <p>Trajetórias e incrementos são descritores geométricos, não medições diretas da dinâmica física das chamas. Uma validação independente é necessária antes de inferências causais.</p>
          <a href="https://github.com/DomingosThiagoCode/BurnGeoFlow/blob/main/docs/LANDING_SCROLLYTELLING.md" target="_blank" rel="noreferrer">Consultar a proveniência dos quadros <ExternalLink size={15}/></a>
        </div>
      </section>

      <footer className="story-footer">
        <div className="story-footer-kicker">BURNGEOFLOW / ENGENHARIA CARTOGRÁFICA / IME</div>
        <h2>O mapa é o começo<br/>da investigação.</h2>
        <div className="story-footer-actions">
          <a className="story-footer-main" href="/">Entrar no atlas científico <ArrowRight size={20}/></a>
          <a href="https://github.com/DomingosThiagoCode/BurnGeoFlow" target="_blank" rel="noreferrer">Repositório <ExternalLink size={15}/></a>
        </div>
        <div className="story-footer-bottom"><span>BurnGeoFlow · pesquisa acadêmica</span><span>Dados históricos, não monitoramento em tempo real</span><a href="#conteudo">Voltar ao início <ArrowLeft size={13}/></a></div>
      </footer>
    </main>
  </div>;
}
