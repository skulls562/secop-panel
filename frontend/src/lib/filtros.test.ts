import { describe, expect, it } from "vitest";
import { aQuery, leerFiltros, leerPagina } from "./filtros";

describe("filtros de la URL", () => {
  it("solo conserva claves conocidas, recortadas y sin vacíos", () => {
    const filtros = leerFiltros({ q: "  papelería ", ciudad: "", admin: "1", orden: ["-valor", "fecha"] });
    expect(filtros).toEqual({ q: "papelería", orden: "-valor" });
  });

  it("recorta valores excesivamente largos", () => {
    expect(leerFiltros({ q: "x".repeat(500) }).q).toHaveLength(200);
  });

  it("lee la página y cae a 1 si es inválida", () => {
    expect(leerPagina({ page: "3" })).toBe(3);
    expect(leerPagina({ page: "-2" })).toBe(1);
    expect(leerPagina({ page: "1.5" })).toBe(1);
    expect(leerPagina({})).toBe(1);
  });

  it("construye la query con codificación y página", () => {
    expect(aQuery({ q: "a b&c" }, 2)).toBe("?q=a+b%26c&page=2");
    expect(aQuery({}, 1)).toBe("");
  });
});
