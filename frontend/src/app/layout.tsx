import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SCRIPT_TEMA } from "@/components/ThemeToggle";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "secop-panel", template: "%s · secop-panel" },
  description: "Panel de contratación pública abierta (SECOP II) de Medellín y Bogotá.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body>
        <a className="saltar" href="#contenido">
          Saltar al contenido
        </a>
        {children}
        <footer className="pie">
          Datos abiertos de SECOP II (datos.gov.co, dataset p6dx-8zbt). Proyecto de portafolio; no es un sitio oficial.
        </footer>
      </body>
    </html>
  );
}
