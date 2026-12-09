import type { Metadata } from "next";
import { Cabecera } from "@/components/Cabecera";
import { EstadoError, EstadoVacio } from "@/components/Estados";
import { FormularioFiltros } from "@/components/FormularioFiltros";
import { Paginacion } from "@/components/Paginacion";
import { TarjetaProceso } from "@/components/TarjetaProceso";
import { ApiError, obtenerProcesos } from "@/lib/api";
import { formatearEntero } from "@/lib/format";
import { leerFiltros, leerPagina } from "@/lib/filtros";

export const metadata: Metadata = { title: "Búsqueda de procesos" };

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function Pagina({ searchParams }: Props) {
  const crudos = await searchParams;
  const filtros = leerFiltros(crudos);
  const pagina = leerPagina(crudos);
  const hayFiltros = Object.keys(filtros).length > 0;

  let contenido;
  try {
    const datos = await obtenerProcesos(filtros, pagina);
    contenido =
      datos.results.length === 0 ? (
        <EstadoVacio hayFiltros={hayFiltros} />
      ) : (
        <>
          <p className="resumen" aria-live="polite">
            {formatearEntero(datos.count)} procesos encontrados
          </p>
          <ul className="lista">
            {datos.results.map((p) => (
              <li key={p.id_proceso}>
                <TarjetaProceso proceso={p} />
              </li>
            ))}
          </ul>
          <Paginacion filtros={filtros} pagina={pagina} total={datos.count} />
        </>
      );
  } catch (error) {
    contenido = <EstadoError mensaje={error instanceof ApiError ? error.message : "Error inesperado."} />;
  }

  return (
    <>
      <Cabecera actual="busqueda" />
      <main id="contenido" className="principal">
        <h1>Procesos de contratación</h1>
        <FormularioFiltros filtros={filtros} />
        {contenido}
      </main>
    </>
  );
}
