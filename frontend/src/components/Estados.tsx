import Link from "next/link";

export function EstadoVacio({ hayFiltros }: { hayFiltros: boolean }) {
  return (
    <section className="estado" aria-labelledby="vacio-titulo">
      <h2 id="vacio-titulo">Sin resultados</h2>
      <p>
        {hayFiltros
          ? "Ningún proceso coincide con estos filtros. Prueba con menos condiciones."
          : "La base todavía no tiene procesos cargados."}
      </p>
      {hayFiltros && (
        <Link href="/" className="boton boton-sec">
          Quitar filtros
        </Link>
      )}
    </section>
  );
}

export function EstadoError({ mensaje }: { mensaje: string }) {
  return (
    <section className="estado estado-error" role="alert">
      <h2>No pudimos cargar los datos</h2>
      <p>{mensaje}</p>
      <p>Verifica que el backend esté en marcha y vuelve a intentarlo.</p>
    </section>
  );
}

export function Esqueleto({ filas = 5 }: { filas?: number }) {
  return (
    <div role="status" aria-live="polite" aria-busy="true">
      <span className="solo-lector">Cargando…</span>
      <ul className="lista" aria-hidden="true">
        {Array.from({ length: filas }, (_, i) => (
          <li key={i} className="esqueleto" />
        ))}
      </ul>
    </div>
  );
}
