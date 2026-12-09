import type { Metadata } from "next";
import Link from "next/link";
import { Barras } from "@/components/Barras";
import { Cabecera } from "@/components/Cabecera";
import { EstadoError } from "@/components/Estados";
import { Kpis } from "@/components/Kpis";
import { ApiError, obtenerEstadisticas } from "@/lib/api";
import { formatearEntero, formatearMes, formatearPesosCompacto } from "@/lib/format";
import { leerFiltros } from "@/lib/filtros";
import { CIUDADES } from "@/lib/tipos";

export const metadata: Metadata = { title: "Estadísticas" };

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function Estadisticas({ searchParams }: Props) {
  const { ciudad } = leerFiltros(await searchParams);
  const ciudadValida = CIUDADES.find((c) => c === ciudad);
  let contenido;
  try {
    const e = await obtenerEstadisticas(ciudadValida ? { ciudad: ciudadValida } : {});
    contenido =
      e.totales.procesos === 0 ? (
        <p>No hay procesos para esta selección.</p>
      ) : (
        <>
          <Kpis totales={e.totales} />
          <div className="graficos">
            <Barras
              titulo="Entidades con más procesos"
              datos={e.por_entidad.map((x) => ({ etiqueta: x.entidad, valor: x.total, texto: formatearEntero(x.total) }))}
            />
            <Barras
              titulo="Procesos por mes"
              datos={e.por_mes.map((x) => ({ etiqueta: formatearMes(x.mes), valor: x.total, texto: formatearEntero(x.total) }))}
            />
            <Barras
              titulo="Valor base por mes"
              datos={e.por_mes.map((x) => ({
                etiqueta: formatearMes(x.mes),
                valor: Number(x.valor_total),
                texto: formatearPesosCompacto(x.valor_total),
              }))}
            />
            <Barras
              titulo="Por tipo de contrato"
              datos={e.por_tipo.map((x) => ({ etiqueta: x.tipo, valor: x.total, texto: formatearEntero(x.total) }))}
            />
          </div>
        </>
      );
  } catch (error) {
    contenido = <EstadoError mensaje={error instanceof ApiError ? error.message : "Error inesperado."} />;
  }
  return (
    <>
      <Cabecera actual="estadisticas" />
      <main id="contenido" className="principal">
        <h1>Estadísticas</h1>
        <nav aria-label="Filtrar por ciudad" className="nav">
          <Link href="/estadisticas" aria-current={ciudadValida ? undefined : "page"}>
            Todas
          </Link>
          {CIUDADES.map((c) => (
            <Link key={c} href={`/estadisticas?ciudad=${encodeURIComponent(c)}`} aria-current={ciudadValida === c ? "page" : undefined}>
              {c}
            </Link>
          ))}
        </nav>
        {contenido}
      </main>
    </>
  );
}
