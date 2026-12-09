import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Cabecera } from "@/components/Cabecera";
import { EstadoError } from "@/components/Estados";
import { FichaProceso } from "@/components/FichaProceso";
import { ApiError, obtenerProceso } from "@/lib/api";

export const metadata: Metadata = { title: "Detalle del proceso" };

export default async function Detalle({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let contenido;
  try {
    const proceso = await obtenerProceso(decodeURIComponent(id));
    if (!proceso) notFound();
    contenido = <FichaProceso proceso={proceso} />;
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    contenido = <EstadoError mensaje={error.message} />;
  }
  return (
    <>
      <Cabecera actual="busqueda" />
      <main id="contenido" className="principal">
        <p>
          <Link href="/">← Volver a la búsqueda</Link>
        </p>
        {contenido}
      </main>
    </>
  );
}
