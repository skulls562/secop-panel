import { expect, test } from "@playwright/test";

test("la búsqueda lista los 60 procesos de la semilla y filtra por ciudad", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("60 procesos encontrados")).toBeVisible();

  await page.getByLabel("Ciudad").selectOption("Bogotá");
  await page.getByRole("button", { name: "Buscar" }).click();
  await expect(page).toHaveURL(/ciudad=Bogot/);
  await expect(page.getByText("30 procesos encontrados")).toBeVisible();
});

test("abre el detalle de un proceso y vuelve", async ({ page }) => {
  await page.goto("/");
  const primero = page.locator("article h3 a").first();
  const objeto = (await primero.textContent()) ?? "";
  await primero.click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(objeto);
  await expect(page.getByText("Identificador")).toBeVisible();
  await page.getByRole("link", { name: /Volver a la búsqueda/ }).click();
  await expect(page.getByRole("heading", { name: "Procesos de contratación" })).toBeVisible();
});

test("muestra el estado vacío cuando nada coincide", async ({ page }) => {
  await page.goto("/?q=zzzzinexistentezzzz");
  await expect(page.getByRole("heading", { name: "Sin resultados" })).toBeVisible();
});

test("un proceso inexistente muestra la página de no encontrado", async ({ page }) => {
  await page.goto("/procesos/CO1.REQ.NOEXISTE");
  await expect(page.getByRole("heading", { name: "No encontrado" })).toBeVisible();
});

test("el tablero de estadísticas muestra totales y gráficos con datos reales", async ({ page }) => {
  await page.goto("/estadisticas");
  await expect(page.getByText("Procesos", { exact: true })).toBeVisible();
  await expect(page.locator(".kpi dd").first()).toHaveText("60");
  await expect(page.getByRole("region", { name: "Entidades con más procesos" })).toBeVisible();
  await expect(page.getByRole("region", { name: "Procesos por mes" })).toBeVisible();
});

test("el modo oscuro se aplica y se recuerda al recargar", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Modo oscuro" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-tema", "dark");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-tema", "dark");
});
