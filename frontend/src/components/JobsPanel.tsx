import {
  type FormEvent, useCallback, useEffect, useRef, useState,
} from "react";
import {
  Activity, CheckCircle2, ChevronDown, Clock3, ArrowDownToLine, Map as MapIcon,
  Database, LoaderCircle, Play, RefreshCw, Terminal, Square,
} from "lucide-react";
import {
  criarJob, listarJobs, logsJob, interromperJob, estadoLocal, type ExecucaoJob, type OrigemJob,
} from "../services/jobs";
import { BASE_API } from "../services/api";

type Props = {
  eventoId: number | null;
  onConcluiu: (idIncendio: number) => void;
  onAbrirEvento: (idIncendio: number) => void;
  abertoInicial?: boolean;
  onStatusAtivo?: (ativo: boolean) => void;
};

const NOMES: Record<ExecucaoJob["status"], string> = {
  queued: "Na fila",
  running: "Executando",
  completed: "Concluído",
  failed: "Falhou",
  interrupted: "Interrompido",
};

const ESTADOS_ATIVOS = new Set(["queued", "running"]);

export function JobsPanel({ eventoId, onConcluiu, onAbrirEvento, abertoInicial = false, onStatusAtivo }: Props) {
  const [expanded, setExpanded] = useState(abertoInicial);
  const [idDigitado, setIdDigitado] = useState("");
  const [idProcessado, setIdProcessado] = useState<number | null>(null);
  const [origem, setOrigem] = useState<OrigemJob>("auto");
  const [ano, setAno] = useState("");
  const [jobs, setJobs] = useState<ExecucaoJob[]>([]);
  const [selecionado, setSelecionado] = useState<string | null>(null);
  const [historicoAberto, setHistoricoAberto] = useState(false);
  const [logAberto, setLogAberto] = useState(false);
  const [linhas, setLinhas] = useState<string[]>([]);
  const [truncado, setTruncado] = useState(false);
  const [criando, setCriando] = useState(false);
  const [interrompendo, setInterrompendo] = useState(false);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const ultimoEstado = useRef(new Map<string, string>());
  const jaConsultou = useRef(false);
  const callback = useRef(onConcluiu);
  callback.current = onConcluiu;

  useEffect(() => {
    if (eventoId !== null) setIdDigitado(String(eventoId));
  }, [eventoId]);

  const atualizar = useCallback(async (signal?: AbortSignal) => {
    const resposta = await listarJobs(signal);
    if (signal?.aborted) return;
    for (const job of resposta) {
      const anterior = ultimoEstado.current.get(job.id);
      if (
        (anterior ? ESTADOS_ATIVOS.has(anterior) : jaConsultou.current)
        && job.status === "completed"
      ) {
        callback.current(job.incendio);
        setAviso(
          job.zip_disponivel ? "ID " + job.incendio + " pronto. Abra no Atlas ou baixe o ZIP." :
          "Pipeline do incêndio " + job.incendio
          + " concluído. Resultados atualizados.",
        );
      }
      ultimoEstado.current.set(job.id, job.status);
    }
    jaConsultou.current = true;
    setJobs(resposta);
    setSelecionado((prev) => resposta.some(j => j.id === prev) ? prev : resposta[0]?.id ?? null);
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    setCarregando(true);
    atualizar(ctrl.signal).catch((err: unknown) => {
      if (ctrl.signal.aborted) return;
      setErro(
        err instanceof Error ? err.message
        : "Não foi possível consultar execuções.",
      );
    }).finally(() => {
      if (!ctrl.signal.aborted) setCarregando(false);
    });
    return () => ctrl.abort();
  }, [atualizar]);

  useEffect(() => {
    const ctrl = new AbortController();
    const polling = () => {
      atualizar(ctrl.signal).catch(() => undefined);
    };
    polling();
    const intervalo = window.setInterval(polling, 2500);
    return () => {
      ctrl.abort();
      window.clearInterval(intervalo);
    };
  }, [atualizar]);

  useEffect(() => {
    if (!expanded || !selecionado || !logAberto) return;
    setLinhas([]);
    setTruncado(false);
    const ctrl = new AbortController();
    const polling = async () => {
      try {
        const dados = await logsJob(selecionado, ctrl.signal);
        if (ctrl.signal.aborted) return;
        setLinhas(dados.lines);
        setTruncado(dados.truncated);
      } catch (err) {
        if (!ctrl.signal.aborted) setErro(
          err instanceof Error ? err.message : "Falha lendo os logs",
        );
      }
    };
    polling();
    const intervalo = window.setInterval(polling, 3000);
    return () => {
      ctrl.abort();
      window.clearInterval(intervalo);
    };
  }, [expanded, selecionado, logAberto]);

  // O histórico da fila pode ter sido limpo: consultar os próprios produtos.
  const idConsulta = Number(idDigitado.trim());
  const ultimaTarefa = jobs.find(j => j.incendio === idConsulta);
  const assinaturaTarefa = ultimaTarefa ? ultimaTarefa.id + ":" + ultimaTarefa.status : "";
  useEffect(() => {
    setIdProcessado(null);
    if (!expanded || !Number.isSafeInteger(idConsulta) || idConsulta <= 0) return;
    const ctrl = new AbortController();
    const timer = window.setTimeout(() => {
      estadoLocal(idConsulta, ctrl.signal).then(v => {
        if (!ctrl.signal.aborted && v.processado) setIdProcessado(idConsulta);
      }).catch(() => undefined);
    }, 300);
    return () => { window.clearTimeout(timer); ctrl.abort(); };
  }, [expanded, idConsulta, assinaturaTarefa]);

  const atual = jobs.find(j => j.id === selecionado) ?? null;
  const jobAtivo = jobs.find(j => j.status === "running");
  const pendentes = jobs.filter(j => j.status === "queued");
  const historico = jobs.filter(j => !ESTADOS_ATIVOS.has(j.status));
  const emExecucao = Boolean(jobAtivo) || pendentes.length > 0;
  useEffect(() => { onStatusAtivo?.(emExecucao); }, [emExecucao, onStatusAtivo]);
  async function interromper(job: ExecucaoJob) {
    const mensagem = job.status === "queued"
      ? "Retirar o ID " + job.incendio + " da fila? Se já tiver iniciado, será interrompido. Tarefas remotas do GEE podem continuar."
      : "Forçar interrupção do ID " + job.incendio + "? Dados já gravados serão mantidos. Tarefas remotas do GEE podem continuar.";
    if (!window.confirm(mensagem)) return;
    setInterrompendo(true); setErro(null); setAviso(null);
    try {
      const resultado = await interromperJob(job.id);
      setAviso(resultado.status === 'interrupted' ? (job.status === "queued" ? "Tarefa retirada da fila." : "Processamento local interrompido.") : 'A execução já mudou de estado: '+NOMES[resultado.status]);
      await atualizar();
    } catch(e) { setErro(e instanceof Error ? e.message : String(e)); }
    finally { setInterrompendo(false); }
  }

  async function iniciar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const id = Number(idDigitado.trim());
    const anoValido = !ano.trim() || (
      Number.isSafeInteger(Number(ano)) &&
      Number(ano) >= 2001 && Number(ano) <= 2020
    );
    if (!Number.isSafeInteger(id) || id <= 0 || id > 2147483647) {
      setErro("O ID precisa ser um inteiro positivo.");
      return;
    }
    if (!anoValido) {
      setErro("Ano opcional deve estar entre 2001 e 2020.");
      return;
    }
    setErro(null);
    setAviso(null);
    setCriando(true);
    try {
      const req = {
        id_incendio: id, origem, patches: true as const,
        ano: ano.trim() && (origem === "auto" || origem === "gee")
          ? Number(ano) : null,
      };
      const novo = await criarJob(req);
      ultimoEstado.current.set(novo.id, novo.status);
      if (novo.status === "completed") callback.current(novo.incendio);
      setSelecionado(novo.id);
      setLogAberto(false);
      setExpanded(true);
      setAviso(novo.status === "queued"
        ? "ID " + novo.incendio + " adicionado à fila. Começará automaticamente quando chegar sua vez."
        : novo.status === "failed"
          ? "Falha ao iniciar o ID " + novo.incendio + ". Confira o histórico."
          : "Tarefa criada. Acompanhe o estado e os logs abaixo.");
      await atualizar();
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Falha ao criar execução");
    } finally {
      setCriando(false);
    }
  }

  return (
    <section className="jobs-panel">
      <button
        type="button" className="jobs-head"
        aria-expanded={expanded}
        aria-controls="jobs-body"
        onClick={() => setExpanded(v => !v)}
      >
        <div className="jobs-head-icon"><Database size={20}/></div>
        <span className="jobs-head-copy">
          <strong>Processamento de incêndios</strong>
          <small>
            P1 conectado por borda/vértice · P2 retrospectivo a partir do maior patch final
          </small>
        </span>
        {emExecucao && <span className="jobs-active-badge">
          <Activity size={13}/> {jobAtivo ? "1 executando" : "Aguardando"} · {pendentes.length} na fila
        </span>}
        <ChevronDown size={19} className={expanded ? "jobs-open-arrow" : ""}/>
      </button>
      {expanded && <div className="jobs-body" id="jobs-body">
        <form onSubmit={iniciar} className="jobs-form">
          <div className="jobs-form-field">
            <label htmlFor="job-fire-id">ID GlobFire</label>
            <input id="job-fire-id" required inputMode="numeric"
              value={idDigitado} onChange={e => setIdDigitado(e.target.value)}
              placeholder="Ex.: 24340828"/>
            {idProcessado === idConsulta && <span className="processed-badge" role="status"><CheckCircle2 size={13}/> Já processado</span>}
          </div>
          <div className="jobs-form-field">
            <label htmlFor="job-origin">Origem dos dados</label>
            <select id="job-origin" value={origem}
              onChange={e => setOrigem(e.target.value as OrigemJob)}>
              <option value="auto">Automática (reusar cache ou consultar GEE)</option>
              <option value="local">Somente dados locais</option>
              <option value="gee">Consultar Earth Engine</option>
              <option value="brutos">Revalidar extração GEE bruta</option>
            </select>
          </div>
          <div className="jobs-form-field jobs-year">
            <label htmlFor="job-year">Ano (opcional)</label>
            <input id="job-year" type="number" inputMode="numeric"
              min={2001} max={2020} placeholder="Ex.: 2020"
              value={ano} onChange={e => setAno(e.target.value)}
              disabled={origem === "local" || origem === "brutos"}/>
          </div>
          <button type="submit" className="job-start"
            disabled={criando}>
            {criando ? <LoaderCircle className="spin" size={16}/> :
              <Play size={15}/>}
            {criando ? "Adicionando…" : emExecucao ? "Adicionar à fila" : "Processar ID"}
          </button>
        </form>

        <p className="jobs-help">Fila automática · Um ID de cada vez · Mantenha o servidor Python ligado.</p>
        {erro && <div className="job-error" role="alert">{erro}</div>}
        {aviso && <div className="job-success" role="status">{aviso}</div>}
        <div className="jobs-section">
          <div className="jobs-history-head">
            <div><Activity size={16}/><strong>Fila de processamento</strong><span className="jobs-count">{pendentes.length} aguardando</span></div>
            <button type="button" className="jobs-refresh" disabled={carregando}
              onClick={() => atualizar().catch(err=>setErro(String(err)))}>
              <RefreshCw size={15}/> Atualizar
            </button>
          </div>
          {!(jobAtivo||pendentes.length) && <p className="jobs-empty">Nenhuma tarefa em execução ou na fila.</p>}
          <div className="jobs-list jobs-queue">
            {[...(jobAtivo ? [jobAtivo] : []), ...pendentes].map(j =>
              <button key={j.id} type="button"
                className={"jobs-row " + (selecionado===j.id?"job-selected":"")}
                onClick={()=>{setSelecionado(j.id);setLogAberto(false);}}>
                <span className="jobs-row-id">ID {j.incendio}</span>
                <span className="jobs-row-source">{j.origem}</span>
                <strong className={"job-status job-status-"+j.status}>
                  {j.status==="running"?<><LoaderCircle className="spin" size={13}/> Executando</>:
                    <><Clock3 size={13}/> {pendentes.findIndex(p=>p.id===j.id)+1}º na fila</>}
                </strong>
              </button>
            )}
          </div>
        </div>
        <div className="jobs-section">
          <div className="jobs-history-head">
            <div><Clock3 size={16}/><strong>Histórico recente</strong><span className="jobs-count">{historico.length} tarefas</span></div>
            {historico.length>3 && <button type="button" className="jobs-refresh" aria-expanded={historicoAberto}
              onClick={()=>setHistoricoAberto(v=>!v)}>
              {historicoAberto?"Mostrar menos":"Ver mais tarefas"} <ChevronDown size={14}/>
            </button>}
          </div>
          {!historico.length && <p className="jobs-empty">Nenhuma tarefa finalizada.</p>}
          <div className="jobs-list jobs-history-scroll">
            {(historicoAberto?historico:historico.slice(0,3)).map(j =>
              <div key={j.id} className={"jobs-history-row "+(selecionado===j.id?"job-selected":"")}>
                <button type="button" className="jobs-row" onClick={()=>{setSelecionado(j.id);setLogAberto(false);}}>
                  <span className="jobs-row-id">ID {j.incendio}</span>
                  <span className="jobs-row-source">{j.patches===true?"P1/P2 + indicadores":"Histórico legado"}</span>
                  <strong className={"job-status job-status-"+j.status}>
                    {j.status==="completed"&&<CheckCircle2 size={13}/>} {NOMES[j.status]}
                  </strong>
                </button>
                {j.zip_disponivel && <div className="jobs-row-actions">
                  <button type="button" className="secondary-button compact" onClick={()=>onAbrirEvento(j.incendio)}>
                    <MapIcon size={14}/> Abrir no Atlas
                  </button>
                  <a className="secondary-button compact" href={BASE_API+"/api/jobs/"+encodeURIComponent(j.id)+"/patches.zip"} download>
                    <ArrowDownToLine size={14}/> ZIP
                  </a>
                </div>}
              </div>
            )}
          </div>
        </div>
        {atual && <div className="job-log-area">
          <div className="jobs-history-head">
            <div><Terminal size={16}/><strong>ID {atual.incendio} · {NOMES[atual.status]}</strong></div>
            <span className="job-exit">Código: {atual.exit_code ?? (atual.status === "queued" ? "aguardando" : atual.status === "running" ? "em andamento" : "—")}</span>
          </div>
          {ESTADOS_ATIVOS.has(atual.status) && <button type="button" className="secondary-button"
            style={{color:"#a53827",borderColor:"#a53827"}} disabled={interrompendo}
            onClick={() => void interromper(atual)}><Square size={15}/>
            {interrompendo ? "Interrompendo…" : atual.status === "queued" ? "Retirar da fila" : "Forçar interrupção"}
          </button>}
          {!ESTADOS_ATIVOS.has(atual.status) && !atual.zip_disponivel && <button
            type="button" className="secondary-button" disabled={criando}
            onClick={() => {setIdDigitado(String(atual.incendio)); setAno(atual.ano ? String(atual.ano) : ""); setOrigem("auto"); setAviso("ID carregado. Clique em Processar ID ou Adicionar à fila.");}}>
            <RefreshCw size={15}/> Processar novamente este ID
          </button>}
          {atual.zip_disponivel && !(historicoAberto?historico:historico.slice(0,3)).some(j=>j.id===atual.id) && <div className="jobs-row-actions">
            <button type="button" className="secondary-button compact" onClick={()=>onAbrirEvento(atual.incendio)}><MapIcon size={14}/> Abrir evento selecionado</button>
            <a className="secondary-button compact" href={BASE_API+"/api/jobs/"+encodeURIComponent(atual.id)+"/patches.zip"} download><ArrowDownToLine size={14}/> Baixar ZIP</a>
          </div>}
          <button type="button" className="secondary-button compact" aria-expanded={logAberto}
            onClick={()=>setLogAberto(v=>!v)}><Terminal size={14}/> {logAberto?"Ocultar logs":"Ver logs"}</button>
          {logAberto && <pre aria-label="Mensagens da execução" className="job-logs">
            {truncado && "... parte inicial omitida ...\n"}
            {atual.status === "queued" ? "Aguardando sua vez na fila…" : linhas.length ? linhas.join("\n") : "Aguardando mensagens do processo..."}
          </pre>}
          {atual.error && <div className="job-error">{atual.error}</div>}
        </div>}
      </div>}
    </section>
  );
}
