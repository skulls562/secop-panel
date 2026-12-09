const ZONA = "America/Bogota";

const pesos = new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", maximumFractionDigits: 0 });
const compacto = new Intl.NumberFormat("es-CO", { notation: "compact", maximumFractionDigits: 1 });
const entero = new Intl.NumberFormat("es-CO");

/** La API entrega los importes como cadenas decimales (sin pérdida de precisión). */
export function formatearPesos(valor: string | number | null | undefined): string {
  if (valor === null || valor === undefined || valor === "") return "Sin valor";
  const numero = Number(valor);
  return Number.isFinite(numero) ? pesos.format(numero) : "Sin valor";
}

export function formatearPesosCompacto(valor: string | number): string {
  const numero = Number(valor);
  return Number.isFinite(numero) ? `$ ${compacto.format(numero)}` : "Sin valor";
}

export function formatearEntero(valor: number): string {
  return entero.format(valor);
}

export function formatearFecha(iso: string): string {
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "Fecha desconocida";
  return new Intl.DateTimeFormat("es-CO", { day: "numeric", month: "short", year: "numeric", timeZone: ZONA }).format(fecha);
}

/** «2026-11» -> «nov 2026». */
export function formatearMes(mes: string): string {
  const [anio, numero] = mes.split("-").map(Number);
  if (!anio || !numero) return mes;
  return new Intl.DateTimeFormat("es-CO", { month: "short", year: "numeric", timeZone: "UTC" }).format(
    new Date(Date.UTC(anio, numero - 1, 1)),
  );
}
