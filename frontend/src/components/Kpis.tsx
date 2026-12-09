import { formatearEntero, formatearPesosCompacto } from "@/lib/format";
import type { Estadisticas } from "@/lib/tipos";

export function Kpis({ totales }: { totales: Estadisticas["totales"] }) {
  const items: [string, string][] = [
    ["Procesos", formatearEntero(totales.procesos)],
    ["Entidades", formatearEntero(totales.entidades)],
    ["Valor base total", formatearPesosCompacto(totales.valor_total)],
    ["Valor base promedio", formatearPesosCompacto(totales.valor_promedio)],
  ];
  return (
    <dl className="kpis">
      {items.map(([nombre, valor]) => (
        <div key={nombre} className="kpi">
          <dt>{nombre}</dt>
          <dd>{valor}</dd>
        </div>
      ))}
    </dl>
  );
}
