import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import type { ProcesoDetalle, ProcesoLista } from "@/lib/tipos";
import { Barras } from "./Barras";
import { Cabecera } from "./Cabecera";
import { EstadoError, EstadoVacio, Esqueleto } from "./Estados";
import { FichaProceso } from "./FichaProceso";
import { FormularioFiltros } from "./FormularioFiltros";
import { Kpis } from "./Kpis";
import { Paginacion, totalPaginas } from "./Paginacion";
import { TarjetaProceso } from "./TarjetaProceso";
import { ThemeToggle } from "./ThemeToggle";

const entidad = { id: 1, nombre: "ALCALDÍA DE MEDELLÍN", ciudad: "Medellín" };
const lista: ProcesoLista = {
  id_proceso: "CO1.REQ.1",
  entidad,
  objeto: "Suministro de papelería",
  descripcion: "Papel y tintas",
  fecha_publicacion: "2026-11-20T15:00:00-05:00",
  estado: "Publicado",
  precio_base: "1500000.00",
};
const detalle: ProcesoDetalle = {
  ...lista,
  entidad: { ...entidad, nit: "890905211", departamento: "Antioquia" },
  url: "https://community.secop.gov.co/x?noticeUID=1",
  duracion: 4,
  unidad_duracion: "día(s)",
};

describe("TarjetaProceso", () => {
  it("muestra objeto enlazado, entidad, valor y estado", () => {
    render(<TarjetaProceso proceso={lista} />);
    expect(screen.getByRole("link", { name: "Suministro de papelería" })).toHaveAttribute("href", "/procesos/CO1.REQ.1");
    expect(screen.getByText("ALCALDÍA DE MEDELLÍN")).toBeInTheDocument();
    expect(screen.getByText(/1\.500\.000/)).toBeInTheDocument();
    expect(screen.getByText("Publicado")).toBeInTheDocument();
  });

  it("indica 'Sin valor' cuando no hay precio", () => {
    render(<TarjetaProceso proceso={{ ...lista, precio_base: null }} />);
    expect(screen.getByText("Sin valor")).toBeInTheDocument();
  });
});

describe("FormularioFiltros", () => {
  it("es un buscador accesible con etiquetas y valores iniciales", () => {
    render(<FormularioFiltros filtros={{ q: "vigilancia", ciudad: "Bogotá", orden: "-valor" }} />);
    expect(screen.getByRole("search")).toBeInTheDocument();
    expect(screen.getByLabelText("Texto en objeto o descripción")).toHaveValue("vigilancia");
    expect(screen.getByLabelText("Ciudad")).toHaveValue("Bogotá");
    expect(screen.getByLabelText("Orden")).toHaveValue("-valor");
    expect(screen.getByRole("button", { name: "Buscar" })).toHaveAttribute("type", "submit");
    expect(screen.getByRole("link", { name: "Limpiar" })).toHaveAttribute("href", "/");
  });
});

describe("Paginacion", () => {
  it("no aparece con una sola página", () => {
    const { container } = render(<Paginacion filtros={{}} pagina={1} total={15} />);
    expect(container).toBeEmptyDOMElement();
  });

  it("deshabilita 'Anterior' en la primera página y conserva los filtros", () => {
    render(<Paginacion filtros={{ q: "x" }} pagina={1} total={45} />);
    expect(screen.getByText("Página 1 de 3")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Anterior" })).toHaveAttribute("aria-disabled", "true");
    expect(screen.getByRole("link", { name: "Siguiente" })).toHaveAttribute("href", "/?q=x&page=2");
  });

  it("calcula el total de páginas", () => {
    expect(totalPaginas(0)).toBe(1);
    expect(totalPaginas(41)).toBe(3);
  });
});

describe("Estados", () => {
  it("el vacío con filtros ofrece quitarlos", () => {
    render(<EstadoVacio hayFiltros />);
    expect(screen.getByRole("link", { name: "Quitar filtros" })).toBeInTheDocument();
  });

  it("el vacío sin filtros no ofrece nada que quitar", () => {
    render(<EstadoVacio hayFiltros={false} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
  });

  it("el error se anuncia como alerta", () => {
    render(<EstadoError mensaje="La API respondió con estado 500." />);
    expect(screen.getByRole("alert")).toHaveTextContent("estado 500");
  });

  it("la carga es un estado accesible y ocupado", () => {
    render(<Esqueleto filas={3} />);
    const estado = screen.getByRole("status");
    expect(estado).toHaveAttribute("aria-busy", "true");
    expect(within(estado).getByText("Cargando…")).toBeInTheDocument();
  });
});

describe("Barras y Kpis", () => {
  it("escala las barras respecto del máximo y muestra los valores como texto", () => {
    render(
      <Barras
        titulo="Procesos por mes"
        datos={[
          { etiqueta: "nov 2026", valor: 10, texto: "10" },
          { etiqueta: "dic 2026", valor: 5, texto: "5" },
        ]}
      />,
    );
    const items = within(screen.getByRole("region", { name: "Procesos por mes" })).getAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[1]?.querySelector<HTMLElement>(".barra-relleno")?.style.width).toBe("50%");
    expect(items[0]).toHaveTextContent("nov 2026");
  });

  it("muestra un mensaje cuando no hay datos", () => {
    render(<Barras titulo="Por tipo" datos={[]} />);
    expect(screen.getByText("Sin datos para esta selección.")).toBeInTheDocument();
  });

  it("presenta los totales como lista de definiciones", () => {
    render(<Kpis totales={{ procesos: 5000, entidades: 434, valor_total: "7923847839207.00", valor_promedio: "1584769567.84" }} />);
    expect(screen.getByText("Procesos").nextElementSibling).toHaveTextContent(/5\.000|5000/);
    expect(screen.getByText("Entidades").nextElementSibling).toHaveTextContent("434");
  });
});

describe("FichaProceso", () => {
  it("muestra los campos presentes y el enlace seguro a SECOP", () => {
    render(<FichaProceso proceso={detalle} />);
    expect(screen.getByRole("heading", { level: 1, name: "Suministro de papelería" })).toBeInTheDocument();
    expect(screen.getByText("4 día(s)")).toBeInTheDocument();
    const enlace = screen.getByRole("link", { name: "Abrir en SECOP II" });
    expect(enlace).toHaveAttribute("rel", "noopener noreferrer");
  });

  it("omite los campos vacíos y no enlaza URLs que no sean https", () => {
    render(<FichaProceso proceso={{ ...detalle, url: "http://inseguro.test", duracion: null, descripcion: "" }} />);
    expect(screen.queryByRole("link")).not.toBeInTheDocument();
    expect(screen.queryByText("Duración")).not.toBeInTheDocument();
  });
});

describe("Cabecera y ThemeToggle", () => {
  beforeEach(() => {
    localStorage.clear();
    delete document.documentElement.dataset.tema;
  });

  it("marca la sección actual con aria-current", () => {
    render(<Cabecera actual="estadisticas" />);
    expect(screen.getByRole("link", { name: "Estadísticas" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Búsqueda" })).not.toHaveAttribute("aria-current");
  });

  it("alterna el modo oscuro y lo recuerda", async () => {
    render(<ThemeToggle />);
    const boton = await screen.findByRole("button", { name: "Modo oscuro" });
    await userEvent.click(boton);
    expect(document.documentElement.dataset.tema).toBe("dark");
    expect(localStorage.getItem("tema-secop-panel")).toBe("dark");
    expect(screen.getByRole("button", { name: "Modo claro" })).toHaveAttribute("aria-pressed", "true");
  });
});
