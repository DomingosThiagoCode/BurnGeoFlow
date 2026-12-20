import { LineChart, type SerieGrafico } from "./LineChart";
import { formatarNumero, nomeDia, numero } from "../services/api";
import type { AnaliseEtapa4, Linha, VisaoEvento } from "../types";
import type { AbaCientifica } from "./ScientificPanels";

type Props = {
  aba: AbaCientifica;
  serie: Linha[];
  resumo: VisaoEvento;
  dia: string;
  transicoes: Linha[];
  selecionarData: (dia: string) => void;
  analise: AnaliseEtapa4 | null;
  carregandoAnalise: boolean;
  erroAnalise: string | null;
};
const verde = "#35756d", terra = "#aa4b36", azul = "#4d7088", roxo = "#786a87";
const linha = (label: string, cor: string, serie: Linha[], campo: string): SerieGrafico =>
  ({label, cor, valores: serie.map(r => numero(r, campo))});
function proporcao(r: Linha, campo: string) {
  const a = numero(r, campo), total = numero(r, "total_km2");
  return a === null || total === null || total <= 0 ? null : 100 * a / total;
}
function dias(a: string, b: string) {
  return (Date.parse(b) - Date.parse(a)) / 86400000;
}

export function PatchPanels({aba, serie, resumo, dia, selecionarData, transicoes, analise, carregandoAnalise, erroAnalise}: Props) {
  const datas = serie.map(r => r.data ?? "");
  const linhaAtual = serie.find(r => r.data === dia);
  const p2obs = resumo.datas_p2 ?? 0;
  const basico = {datas, dataAtual: dia, onSelect: selecionarData};
  const tr = {datas: transicoes.map(r=>r.data_atual ?? ""), dataAtual: dia, onSelect: selecionarData};
  const relativos = analise?.indicadores ?? [];
  const trRelativos = {datas: relativos.map(r => r.data_atual ?? ""), dataAtual: dia, onSelect: selecionarData};
  if (aba === "paisagem") return <>
    <div className="analysis-intro">
      <div><h2>Paisagem e componentes</h2></div>
      <p>Áreas em WGS84 · P1 conectado por borda/vértice · P2 retrospectivo.</p>
    </div>
    {datas.length === 1 ? <section className="panel patch-static">
      <h3>Observação espacial · {nomeDia(datas[0])}</h3>
      <div className="patch-metric-grid">
        <div><small>Maior patch</small><strong>{formatarNumero(numero(linhaAtual,"maior_km2"),4)} km²</strong></div>
        <div><small>Dominância do maior patch</small><strong>{linhaAtual ? formatarNumero(proporcao(linhaAtual,"maior_km2"),1) : "N/D"}%</strong></div>
        <div><small>Componentes P1</small><strong>{formatarNumero(numero(linhaAtual,"patches"),0)}</strong></div>
        <div><small>Perímetro total (LAEA)</small><strong>{formatarNumero(numero(linhaAtual,"perimetro_p1_laea_km"),4)} km</strong></div>
        <div><small>Índice de forma ponderado</small><strong>{formatarNumero(numero(linhaAtual,"indice_forma_medio_ponderado_area"),3)}</strong></div>
        <div><small>Divisão da paisagem (0–1)</small><strong>{formatarNumero(numero(linhaAtual,"fragmentacao_divisao"),3)}</strong></div>
      </div>
      <p className="muted">Uma observação permite caracterizar a paisagem, mas não calcular evolução temporal.</p>
    </section> : <div className="charts-grid">
      <LineChart {...basico} titulo="Área acumulada e componente rastreado" series={[
        linha("P1 total",terra,serie,"total_km2"), linha("P2",verde,serie,"p2_km2"),
      ]}/>
      <LineChart {...basico} titulo="Quantidade de patches P1" unidade="patches"
        series={[linha("Componentes",azul,serie,"patches")]}/>
      <LineChart {...basico} titulo="Maior patch" series={[linha("Maior P1",terra,serie,"maior_km2")]}/>
      <LineChart {...basico} titulo="Dominância e representatividade" unidade="%" series={[
        {label:"Maior patch / P1",cor:azul,valores:serie.map(r=>proporcao(r,"maior_km2"))},
        {label:"P2 / P1",cor:verde,valores:serie.map(r=>proporcao(r,"p2_km2"))},
      ]}/>
      <LineChart {...basico} titulo="Perímetro total dos patches" unidade="km" series={[linha("P1 (LAEA)",azul,serie,"perimetro_p1_laea_km")]}/>
      <LineChart {...basico} titulo="Índice de forma ponderado por área" unidade="adimensional" series={[linha("P1 (LAEA)",verde,serie,"indice_forma_medio_ponderado_area")]}/>
      <LineChart {...basico} titulo="Divisão da paisagem" unidade="0 a 1" series={[linha("1 − soma das participações ao quadrado",roxo,serie,"fragmentacao_divisao")]}/>
    </div>}
    <p className="analysis-caution">A conectividade é uma convenção vetorial. Contagem de patches não é contagem de focos ativos. Forma: P/(2√(πA)), em LAEA local.</p>
  </>;
  if (aba === "expansao") {
    const delta = serie.map((r,i) => {
      if (!i) return null;
      const a = numero(r,"total_km2"), b = numero(serie[i-1],"total_km2");
      return a === null || b === null ? null : a-b;
    });
    const taxa = delta.map((v,i)=>v===null?null:v/dias(datas[i-1],datas[i]));
    return <>
      <div className="analysis-intro"><div><h2>Expansão observada</h2></div>
        <p>Variação líquida da área total e balanço geométrico do P2.</p></div>
      {datas.length < 2 ? <div className="empty-chart">Sem transições: o incêndio possui uma única data.</div> :
        <div className="charts-grid">
          <LineChart {...basico} titulo="Variação líquida de área P1" series={[{label:"A(t) − A(t−1)",cor:terra,valores:delta}]}/>
          <LineChart {...basico} titulo="Taxa líquida no intervalo real" unidade="km²/dia"
            series={[{label:"Variação / dias",cor:terra,valores:taxa}]}/>
          <LineChart {...tr} titulo="Área nova e perda geométrica P1" series={[
            linha("Área nova observada",terra,transicoes,"area_nova_evento_km2"),
            linha("Perda",roxo,transicoes,"area_perdida_evento_km2"),
          ]}/>
          <LineChart {...tr} titulo="Surgimentos, fusões e divisões" unidade="eventos geométricos" series={[
            linha("Surgimentos sem sobreposição",azul,transicoes,"eventos_surgimento_sem_sobreposicao"),
            linha("Fusões",verde,transicoes,"eventos_convergencia"),
            linha("Divisões",roxo,transicoes,"eventos_divisao"),
          ]}/>
          <LineChart {...tr} titulo="Taxa de área nova observada" unidade="km²/dia" series={[linha("Área nova / dias",terra,transicoes,"taxa_nova_evento_km2_dia")]}/>
          {p2obs > 1 ? <LineChart {...basico} titulo="Balanço do P2" series={[
            linha("Área nova observada",terra,serie,"nova_p2_km2"),
            linha("Área anterior incorporada",verde,serie,"incorporada_km2"),
            linha("Perda geométrica",roxo,serie,"perda_p2_km2"),
          ]}/> : <div className="empty-chart">P2 tem somente uma posição; sem balanço temporal.</div>}
        </div>}
      <p className="analysis-caution">O eixo representa observações; a taxa considera os dias reais. Variação líquida de P1 não equivale automaticamente à área recém-queimada quando há perdas.</p>
    </>;
  }
  if (aba === "forma") return <>
    <div className="analysis-intro"><h2>Forma e deformação do P2</h2><p>Medidas em LAEA local, sobre a linhagem do maior patch final.</p></div>
    <section className="panel patch-static">
      <div className="patch-metric-grid">
        <div><small>Índice de forma</small><strong>{formatarNumero(numero(linhaAtual,"p2_indice_forma"),3)}</strong></div>
        <div><small>Perímetro</small><strong>{formatarNumero(numero(linhaAtual,"p2_perimetro_laea_km"),4)} km</strong></div>
      </div>
      {p2obs < 2 && <p className="muted">Uma posição P2: forma estática válida; deformação temporal não aplicável.</p>}
    </section>
    {p2obs > 1 && <div className="charts-grid">
      <LineChart {...basico} titulo="Índice de forma P2" unidade="adimensional" series={[linha("Forma",verde,serie,"p2_indice_forma")]}/>
      <LineChart {...basico} titulo="Perímetro P2" unidade="km" series={[linha("Perímetro",terra,serie,"p2_perimetro_laea_km")]}/>
      <LineChart {...basico} titulo="Similaridade de Jaccard" unidade="0 a 1" series={[linha("Interseção / união",azul,serie,"jaccard_geometrico")]}/>
      <LineChart {...basico} titulo="Variação do índice de forma" unidade="adimensional" series={[linha("Δ forma",roxo,serie,"delta_indice_forma")]}/>
      {carregandoAnalise && <div className="empty-chart">Carregando razões TR…</div>}
      {erroAnalise && <div role="alert" className="empty-chart">{erroAnalise}</div>}
      {!carregandoAnalise && !erroAnalise && analise && !relativos.some(r => r.tr_razao_area_atual_anterior != null) &&
        <div className="empty-chart">Razões TR indisponíveis nessa versão dos indicadores.</div>}
      {relativos.some(r => r.tr_razao_area_atual_anterior != null) && <>
        <LineChart {...trRelativos} titulo="Escala e razão de forma (atual/anterior)" unidade="adimensional" series={[
          linha("Área",terra,relativos,"tr_razao_area_atual_anterior"),
          linha("Fator de forma",verde,relativos,"tr_razao_forma_atual_anterior"),
        ]}/>
        <LineChart {...trRelativos} titulo="Assimetria da variação dos eixos TR" unidade="adimensional" series={[
          linha("Extensão N–S / L–O",azul,relativos,"tr_assimetria_ns_lo"),
        ]}/>
        <LineChart {...trRelativos} titulo="Extensões projetadas dos descritores TR" unidade="km" series={[
          linha("Norte–Sul",azul,relativos,"tr_extent_ns_km"), linha("Leste–Oeste",roxo,relativos,"tr_extent_lo_km"),
        ]}/>
      </>}
    </div>}
    {p2obs > 1 && <p className="analysis-caution">As razões de área e de forma comparam a data atual com a anterior. A assimetria usa diferenças dos extremos TR projetados, em valor absoluto; o denominador zero é indefinido, não zero.</p>}
  </>;
  return null;
}
