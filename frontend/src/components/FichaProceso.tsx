import { formatearFecha, formatearPesos } from "@/lib/format";
import type { ProcesoDetalle } from "@/lib/tipos";

export function FichaProceso({ proceso }: { proceso: ProcesoDetalle }) {
  const duracion = proceso.duracion ? `${proceso.duracion} ${proceso.unidad_duracion ?? ""}`.trim() : null;
  const filas: [string, string | null | undefined][] = [
    ["Identificador", proceso.id_proceso],
    ["Entidad", `${proceso.entidad.nombre} (${proceso.entidad.ciudad})`],
    ["Publicado", formatearFecha(proceso.fecha_publicacion)],
    ["Valor base", formatearPesos(proceso.precio_base)],
    ["Estado", proceso.estado],
    ["Fase", proceso.fase],
    ["Modalidad", proceso.modalidad],
    ["Tipo de contrato", proceso.tipo_contrato],
    ["Duración", duracion],
  ];
  return (
    <>
      <h1>{proceso.objeto}</h1>
      <dl className="ficha">
        {filas
          .filter(([, v]) => v)
          .map(([k, v]) => (
            <div key={k} style={{ display: "contents" }}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        {proceso.descripcion && (
          <div style={{ display: "contents" }}>
            <dt>Descripción</dt>
            <dd>{proceso.descripcion}</dd>
          </div>
        )}
        {proceso.url?.startsWith("https://") && (
          <div style={{ display: "contents" }}>
            <dt>Aviso en SECOP II</dt>
            <dd>
              <a href={proceso.url} rel="noopener noreferrer" target="_blank">
                Abrir en SECOP II
              </a>
            </dd>
          </div>
        )}
      </dl>
    </>
  );
}
