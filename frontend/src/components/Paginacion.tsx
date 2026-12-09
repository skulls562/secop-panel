import Link from "next/link";
import { aQuery, type Filtros } from "@/lib/filtros";
import { TAMANO_PAGINA } from "@/lib/tipos";

export function totalPaginas(total: number): number {
  return Math.max(1, Math.ceil(total / TAMANO_PAGINA));
}

export function Paginacion({ filtros, pagina, total }: { filtros: Filtros; pagina: number; total: number }) {
  const paginas = totalPaginas(total);
  if (paginas <= 1) return null;
  const anterior = pagina > 1;
  const siguiente = pagina < paginas;
  return (
    <nav className="paginacion" aria-label="Paginación">
      <Link href={`/${aQuery(filtros, pagina - 1)}`} aria-disabled={!anterior} tabIndex={anterior ? undefined : -1} rel="prev">
        Anterior
      </Link>
      <span aria-live="polite">
        Página {pagina} de {paginas}
      </span>
      <Link href={`/${aQuery(filtros, pagina + 1)}`} aria-disabled={!siguiente} tabIndex={siguiente ? undefined : -1} rel="next">
        Siguiente
      </Link>
    </nav>
  );
}
