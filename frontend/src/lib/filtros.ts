/** Parámetros de búsqueda de la URL <-> parámetros de la API (con lista blanca). */

export const CLAVES_FILTRO = ["q", "entidad", "ciudad", "desde", "hasta", "valor_min", "valor_max", "orden"] as const;
export type ClaveFiltro = (typeof CLAVES_FILTRO)[number];
export type Filtros = Partial<Record<ClaveFiltro, string>>;
type ParamsCrudos = Record<string, string | string[] | undefined>;

const MAX_LARGO = 200;

/** Conserva solo claves conocidas, un valor por clave, recortado y sin vacíos. */
export function leerFiltros(crudos: ParamsCrudos): Filtros {
  const filtros: Filtros = {};
  for (const clave of CLAVES_FILTRO) {
    const bruto = crudos[clave];
    const valor = (Array.isArray(bruto) ? bruto[0] : bruto)?.trim().slice(0, MAX_LARGO);
    if (valor) filtros[clave] = valor;
  }
  return filtros;
}

export function leerPagina(crudos: ParamsCrudos): number {
  const bruto = crudos.page;
  const numero = Number(Array.isArray(bruto) ? bruto[0] : bruto);
  return Number.isInteger(numero) && numero >= 1 && numero <= 100_000 ? numero : 1;
}

export function aQuery(filtros: Filtros, pagina?: number): string {
  const params = new URLSearchParams(Object.entries(filtros).filter(([, v]) => v));
  if (pagina && pagina > 1) params.set("page", String(pagina));
  const texto = params.toString();
  return texto ? `?${texto}` : "";
}
