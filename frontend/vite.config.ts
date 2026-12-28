import { fileURLToPath } from "node:url";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Shows text in the chosen language. Set here and not in react(), which would bundle a second copy of i18n in development.
  oxc: { jsx: { importSource: "@/i18n" } },
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  // The server's security policy blocks data: fonts, so keep every asset as a file.
  build: { assetsInlineLimit: 0, chunkSizeWarningLimit: 800 },
  server: { port: 5173, strictPort: true, proxy: { "/api": "http://localhost:8010" } },
});
