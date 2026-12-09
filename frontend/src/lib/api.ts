import { aQuery, type Filtros } from "./filtros";
import { TAMANO_PAGINA, type Estadisticas, type Pagina, type ProcesoDetalle } from "./tipos";

/** URL de la API (solo servidor). En Docker apunta al servicio `backend`. */
const base = () => (process.env.API_URL ?? "http://localhost:8000/api").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    mensaje: string,
    readonly estado?: number,
  ) {
    super(mensaje);
    this.name = "ApiError";
  }
}

async function pedir<T>(ruta: string): Promise<T | null> {
  let resp: Response;
  try {
    resp = await fetch(`${base()}${ruta}`, { cache: "no-store", headers: { Accept: "application/json" } });
  } catch {
    throw new ApiError("No se pudo conectar con la API del panel.");
  }
  if (resp.status === 404) return null;
  if (!resp.ok) throw new ApiError(`La API respondió con estado ${resp.status}.`, resp.status);
  return (await resp.json()) as T;
}

export async function obtenerProcesos(filtros: Filtros, pagina: number): Promise<Pagina> {
  const consulta = aQuery({ ...filtros }, pagina);
  const sep = consulta ? "&" : "?";
  const datos = await pedir<Pagina>(`/procesos/${consulta}${sep}page_size=${TAMANO_PAGINA}`);
  // Una página fuera de rango (404) se trata como lista vacía.
  return datos ?? { count: 0, results: [] };
}

export function obtenerProceso(id: string): Promise<ProcesoDetalle | null> {
  return pedir<ProcesoDetalle>(`/procesos/${encodeURIComponent(id)}/`);
}

export async function obtenerEstadisticas(filtros: Filtros): Promise<Estadisticas> {
  const datos = await pedir<Estadisticas>(`/estadisticas/${aQuery(filtros)}`);
  if (!datos) throw new ApiError("Estadísticas no disponibles.", 404);
  return datos;
}
