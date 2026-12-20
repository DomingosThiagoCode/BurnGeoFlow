export type LinhaNumerica = Record<string, string | null>;

export function numero(r: LinhaNumerica | null | undefined, campo: string): number | null {
  const valor = r?.[campo];
  if (valor === undefined || valor === null || valor.trim() === "") return null;
  const n = Number(valor);
  return Number.isFinite(n) ? n : null;
}

export function nomeDia(iso: string): string {
  const [ano, mes, dia] = iso.split("-");
  return dia + "/" + mes + "/" + ano;
}

export function formatarNumero(n: number | null, casas = 2): string {
  return n === null
    ? "N/D"
    : n.toLocaleString("pt-BR", {
        minimumFractionDigits: casas,
        maximumFractionDigits: casas,
      });
}

/** Período calendário inclusivo (não a contagem de observações). */
export function duracaoObservada(inicio?: string | null, fim?: string | null): number | null {
  if (!inicio || !fim || !/^\d{4}-\d{2}-\d{2}$/.test(inicio) || !/^\d{4}-\d{2}-\d{2}$/.test(fim)) return null;
  const a = Date.parse(inicio), b = Date.parse(fim);
  if (!Number.isFinite(a) || !Number.isFinite(b) || b < a) return null;
  if (new Date(a).toISOString().slice(0,10) !== inicio || new Date(b).toISOString().slice(0,10) !== fim) return null;
  return (b - a) / 86400000 + 1;
}
