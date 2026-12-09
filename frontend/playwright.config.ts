import { defineConfig } from "@playwright/test";

const PUERTO_API = 8765;
const PUERTO_WEB = 3100;

/** E2E contra el backend real de Django con la semilla (60 procesos reales) y el front compilado. */
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  fullyParallel: false,
  reporter: [["list"]],
  use: { baseURL: `http://127.0.0.1:${PUERTO_WEB}`, locale: "es-CO", trace: "retain-on-failure" },
  webServer: [
    {
      command:
        "uv run python manage.py migrate --noinput && uv run python manage.py cargar_semilla && " +
        `uv run python manage.py runserver 127.0.0.1:${PUERTO_API} --noreload`,
      cwd: "../backend",
      url: `http://127.0.0.1:${PUERTO_API}/api/salud/`,
      timeout: 120_000,
      reuseExistingServer: false,
      env: {
        DJANGO_DEBUG: "1",
        DATABASE_URL: "sqlite:///e2e.sqlite3",
        CORS_ALLOWED_ORIGINS: `http://127.0.0.1:${PUERTO_WEB}`,
        PYTHONUTF8: "1",
      },
    },
    {
      command: `npm run build && npx next start -H 127.0.0.1 -p ${PUERTO_WEB}`,
      url: `http://127.0.0.1:${PUERTO_WEB}`,
      timeout: 240_000,
      reuseExistingServer: false,
      env: { API_URL: `http://127.0.0.1:${PUERTO_API}/api` },
    },
  ],
});
