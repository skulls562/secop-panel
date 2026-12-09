import Link from "next/link";
import type { Filtros } from "@/lib/filtros";
import { CIUDADES } from "@/lib/tipos";

const ORDENES = [
  { valor: "", texto: "Más recientes" },
  { valor: "fecha", texto: "Más antiguos" },
  { valor: "-valor", texto: "Mayor valor" },
  { valor: "valor", texto: "Menor valor" },
];

/** Formulario GET: funciona sin JavaScript y deja la búsqueda en la URL (compartible). */
export function FormularioFiltros({ filtros }: { filtros: Filtros }) {
  return (
    <form className="filtros" method="get" action="/" role="search" aria-label="Filtros de búsqueda">
      <label className="campo-ancho">
        Texto en objeto o descripción
        <input type="search" name="q" defaultValue={filtros.q ?? ""} maxLength={200} />
      </label>
      <label>
        Entidad
        <input type="text" name="entidad" defaultValue={filtros.entidad ?? ""} maxLength={200} />
      </label>
      <label>
        Ciudad
        <select name="ciudad" defaultValue={filtros.ciudad ?? ""}>
          <option value="">Todas</option>
          {CIUDADES.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </label>
      <label>
        Publicado desde
        <input type="date" name="desde" defaultValue={filtros.desde ?? ""} />
      </label>
      <label>
        Publicado hasta
        <input type="date" name="hasta" defaultValue={filtros.hasta ?? ""} />
      </label>
      <label>
        Valor mínimo (COP)
        <input type="number" name="valor_min" min={0} step={1} inputMode="numeric" defaultValue={filtros.valor_min ?? ""} />
      </label>
      <label>
        Valor máximo (COP)
        <input type="number" name="valor_max" min={0} step={1} inputMode="numeric" defaultValue={filtros.valor_max ?? ""} />
      </label>
      <label>
        Orden
        <select name="orden" defaultValue={filtros.orden ?? ""}>
          {ORDENES.map((o) => (
            <option key={o.valor} value={o.valor}>
              {o.texto}
            </option>
          ))}
        </select>
      </label>
      <div className="acciones">
        <button type="submit" className="boton">
          Buscar
        </button>
        <Link href="/" className="boton boton-sec">
          Limpiar
        </Link>
      </div>
    </form>
  );
}
