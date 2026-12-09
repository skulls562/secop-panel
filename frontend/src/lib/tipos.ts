/** Tipos de la API, derivados del esquema OpenAPI generado (`npm run types`). */
import type { components } from "./api-types";

export type ProcesoLista = components["schemas"]["ProcesoLista"];
export type ProcesoDetalle = components["schemas"]["ProcesoDetalle"];
export type Estadisticas = components["schemas"]["Estadisticas"];
export type Pagina = components["schemas"]["PaginatedProcesoListaList"];

export const CIUDADES = ["Medellín", "Bogotá"] as const;
export const TAMANO_PAGINA = 20;
