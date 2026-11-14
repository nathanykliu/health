import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// in local dev, send /api calls to the fastapi server on port 8000
export default defineConfig({
  plugins: [react()],
  server: { proxy: { "/api": "http://localhost:8000" } },
});
