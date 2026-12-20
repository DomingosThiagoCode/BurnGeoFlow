import { LineChart, type SerieGrafico } from "./LineChart";
import { formatarNumero, nomeDia, numero } from "../services/api";
import type { Linha, VisaoEvento } from "../types";
import type { AbaCientifica } from "./ScientificPanels";

type Props = {
  aba: AbaCientifica;
  serie: Linha[];
  resumo: VisaoEvento;
  dia: string;
  selecionarData: (dia: string) => void;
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

export function PatchPanels({aba, serie, resumo, dia, selecionarData}: Props) {
  const datas = serie.map(r => r.data ?? "");
  const linhaAtual = serie.find(r => r.data === dia);
  const p2obs = resumo.datas_p2 ?? 0;
  const basico = {datas, dataAtual: dia, onSelect: selecionarData};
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
    </div>}
    <p className="analysis-caution">A conectividade é uma convenção vetorial. Contagem de patches não é contagem de focos ativos. Índices de forma e fragmentação adicionais ainda não foram calculados nesta exportação.</p>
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
          {p2obs > 1 ? <LineChart {...basico} titulo="Balanço do P2" series={[
            linha("Área nova observada",terra,serie,"nova_p2_km2"),
            linha("Área anterior incorporada",verde,serie,"incorporada_km2"),
            linha("Perda geométrica",roxo,serie,"perda_p2_km2"),
          ]}/> : <div className="empty-chart">P2 tem somente uma posição; sem balanço temporal.</div>}
        </div>}
      <p className="analysis-caution">O eixo representa observações; a taxa considera os dias reais. Variação líquida de P1 não equivale automaticamente à área recém-queimada quando há perdas.</p>
    </>;
  }
  return <section className="panel patch-static">
    <h3>{aba === "movimento" ? "Movimento" : aba === "direcoes" ? "Direções" : "Forma"}</h3>
    <p>{p2obs < 2 ? "O P2 tem apenas uma posição. Não existem transições para analisar movimento ou direção. " : ""}
      Os indicadores específicos de TR/IGT e de forma ainda não foram integrados à metodologia atual. Nenhum resultado legado será reutilizado para estes patches.</p>
  </section>;
}
