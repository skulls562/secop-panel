"use client";

import { useEffect, useState } from "react";

type Tema = "light" | "dark";
const CLAVE = "tema-secop-panel";

/** Script que corre antes de pintar para evitar el parpadeo del tema (ver layout). */
export const SCRIPT_TEMA = `try{var t=localStorage.getItem("${CLAVE}")||(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light");document.documentElement.dataset.tema=t}catch(e){}`;

export function ThemeToggle() {
  const [tema, setTema] = useState<Tema | null>(null);

  useEffect(() => {
    setTema(document.documentElement.dataset.tema === "dark" ? "dark" : "light");
  }, []);

  function alternar() {
    const siguiente: Tema = tema === "dark" ? "light" : "dark";
    document.documentElement.dataset.tema = siguiente;
    try {
      localStorage.setItem(CLAVE, siguiente);
    } catch {
      /* almacenamiento no disponible: el cambio vale solo para esta visita */
    }
    setTema(siguiente);
  }

  return (
    <button type="button" className="boton boton-sec" onClick={alternar} aria-pressed={tema === "dark"}>
      {tema === "dark" ? "Modo claro" : "Modo oscuro"}
    </button>
  );
}
