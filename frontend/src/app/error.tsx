"use client";

import { EstadoError } from "@/components/Estados";

export default function ErrorGlobal({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="principal" id="contenido">
      <EstadoError mensaje="Ocurrió un error al mostrar esta página." />
      <p style={{ textAlign: "center" }}>
        <button type="button" className="boton" onClick={reset}>
          Reintentar
        </button>
      </p>
    </main>
  );
}
