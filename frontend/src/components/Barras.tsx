export type DatoBarra = { etiqueta: string; valor: number; texto: string };

/** Gráfico de barras en HTML/CSS: una lista accesible, sin librerías. */
export function Barras({ titulo, datos }: { titulo: string; datos: DatoBarra[] }) {
  const id = `g-${titulo.toLowerCase().replace(/\W+/g, "-")}`;
  const maximo = Math.max(1, ...datos.map((d) => d.valor));
  return (
    <section className="grafico" aria-labelledby={id}>
      <h2 id={id}>{titulo}</h2>
      {datos.length === 0 ? (
        <p>Sin datos para esta selección.</p>
      ) : (
        <ul className="barras">
          {datos.map((d) => (
            <li key={d.etiqueta} className="barra-fila">
              <div className="barra-etiqueta">
                <span>{d.etiqueta}</span>
                <span className="barra-valor">{d.texto}</span>
              </div>
              <div className="barra-pista" aria-hidden="true">
                <div className="barra-relleno" style={{ width: `${Math.max(2, (d.valor / maximo) * 100)}%` }} />
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
