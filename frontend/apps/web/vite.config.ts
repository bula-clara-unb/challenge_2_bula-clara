import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type ProxyOptions } from 'vite';

// O app chama /api; o proxy tira o /api e manda para o FastAPI. Vale no dev e no preview.
const proxy: Record<string, ProxyOptions> = {
  '/api': {
    target: process.env.BULA_API ?? 'http://127.0.0.1:8000',
    changeOrigin: true,
    rewrite: (caminho) => caminho.replace(/^\/api/, ''),
  },
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy },
  preview: { proxy },
});
