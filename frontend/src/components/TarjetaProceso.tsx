import Link from "next/link";
import { formatearFecha, formatearPesos } from "@/lib/format";
import type { ProcesoLista } from "@/lib/tipos";

export function TarjetaProceso({ proceso }: { proceso: ProcesoLista }) {
  return (
    <article className="tarjeta">
      <h3>
        <Link href={`/procesos/${encodeURIComponent(proceso.id_proceso)}`}>{proceso.objeto}</Link>
      </h3>
      <ul className="meta">
        <li>{proceso.entidad.nombre}</li>
        <li>{proceso.entidad.ciudad}</li>
        <li>
          <time dateTime={proceso.fecha_publicacion}>{formatearFecha(proceso.fecha_publicacion)}</time>
        </li>
        <li>{formatearPesos(proceso.precio_base)}</li>
        {proceso.estado && <li className="etiqueta">{proceso.estado}</li>}
      </ul>
      {proceso.descripcion && <p className="descripcion">{proceso.descripcion}</p>}
    </article>
  );
}
