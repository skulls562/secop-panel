import Link from "next/link";
import { Cabecera } from "@/components/Cabecera";

export default function NoEncontrado() {
  return (
    <>
      <Cabecera />
      <main id="contenido" className="principal">
        <section className="estado">
          <h1>No encontrado</h1>
          <p>El proceso o la página que buscas no existe.</p>
          <Link href="/" className="boton">
            Volver a la búsqueda
          </Link>
        </section>
      </main>
    </>
  );
}
