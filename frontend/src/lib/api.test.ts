import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, obtenerEstadisticas, obtenerProceso, obtenerProcesos } from "./api";

function responder(estado: number, cuerpo: unknown = {}) {
  const fetchSimulado = vi.fn().mockResolvedValue(new Response(JSON.stringify(cuerpo), { status: estado }));
  vi.stubGlobal("fetch", fetchSimulado);
  return fetchSimulado;
}

afterEach(() => vi.unstubAllGlobals());

describe("cliente de la API", () => {
  it("pide procesos con filtros, página y tamaño de página", async () => {
    const f = responder(200, { count: 1, results: [] });
    await obtenerProcesos({ q: "vigilancia", ciudad: "Bogotá" }, 2);
    const url = String(f.mock.calls[0]?.[0]);
    expect(url).toContain("/procesos/?q=vigilancia&ciudad=Bogot%C3%A1&page=2&page_size=20");
  });

  it("trata una página fuera de rango (404) como lista vacía", async () => {
    responder(404);
    await expect(obtenerProcesos({}, 99)).resolves.toEqual({ count: 0, results: [] });
  });

  it("devuelve null si el proceso no existe y codifica el id", async () => {
    const f = responder(404);
    await expect(obtenerProceso("CO1/../x")).resolves.toBeNull();
    expect(String(f.mock.calls[0]?.[0])).toContain("CO1%2F..%2Fx");
  });

  it("convierte errores del servidor en ApiError con estado", async () => {
    responder(500);
    await expect(obtenerEstadisticas({})).rejects.toMatchObject({ name: "ApiError", estado: 500 });
  });

  it("convierte fallos de red en ApiError", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(obtenerProcesos({}, 1)).rejects.toBeInstanceOf(ApiError);
  });
});
