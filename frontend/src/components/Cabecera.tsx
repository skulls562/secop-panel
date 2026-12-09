import Link from "next/link";
import { ThemeToggle } from "./ThemeToggle";

export type Seccion = "busqueda" | "estadisticas";

export function Cabecera({ actual }: { actual?: Seccion }) {
  return (
    <header className="cabecera">
      <div className="cabecera-interior">
        <Link href="/" className="marca">
          secop-panel
        </Link>
        <nav className="nav" aria-label="Principal">
          <Link href="/" aria-current={actual === "busqueda" ? "page" : undefined}>
            Búsqueda
          </Link>
          <Link href="/estadisticas" aria-current={actual === "estadisticas" ? "page" : undefined}>
            Estadísticas
          </Link>
        </nav>
        <ThemeToggle />
      </div>
    </header>
  );
}
