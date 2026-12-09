import { describe, expect, it } from "vitest";
import { formatearEntero, formatearFecha, formatearMes, formatearPesos, formatearPesosCompacto } from "./format";

describe("formato", () => {
  it("formatea pesos colombianos desde cadenas decimales", () => {
    expect(formatearPesos("8437500.00")).toMatch(/8\.437\.500/);
  });

  it("indica 'Sin valor' para nulos, vacíos y no numéricos", () => {
    expect(formatearPesos(null)).toBe("Sin valor");
    expect(formatearPesos("")).toBe("Sin valor");
    expect(formatearPesos("abc")).toBe("Sin valor");
  });

  it("compacta importes grandes", () => {
    expect(formatearPesosCompacto("7923847839207")).toContain("$");
    expect(formatearPesosCompacto("x")).toBe("Sin valor");
  });

  it("formatea la fecha en zona de Bogotá", () => {
    expect(formatearFecha("2026-12-02T02:00:00Z")).toMatch(/1.*dic.*2026/); // 21:00 del día 1 en Bogotá
    expect(formatearFecha("no-es-fecha")).toBe("Fecha desconocida");
  });

  it("formatea el mes y tolera entradas raras", () => {
    expect(formatearMes("2026-11")).toMatch(/nov.*2026/);
    expect(formatearMes("basura")).toBe("basura");
  });

  it("separa miles con el formato colombiano", () => {
    expect(formatearEntero(5000)).toMatch(/5\.000|5000/);
  });
});
