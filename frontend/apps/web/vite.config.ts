import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { createRequire } from 'node:module';
import { defineConfig, type ProxyOptions } from 'vite';
import { VitePWA } from 'vite-plugin-pwa';
import { pluginSoPesosUsados } from './scripts/pesos-dos-icones.ts';

// O app chama /api; o proxy tira o /api e manda para o FastAPI. Vale no dev e no preview.
const proxy: Record<string, ProxyOptions> = {
  '/api': {
    target: process.env.BULA_API ?? 'http://127.0.0.1:8000',
    changeOrigin: true,
    rewrite: (caminho) => caminho.replace(/^\/api/, ''),
  },
};

// O pacote não exporta o caminho do build de produção; achamos pelo de desenvolvimento, que fica ao lado.
function reactRouterDeProducao(): string {
  const desenvolvimento = createRequire(import.meta.url).resolve('react-router');
  return desenvolvimento.replace(/development[\\/]index\.m?js$/, 'production/index.mjs');
}

export default defineConfig(({ command }) => ({
  // O React Router 7 aponta o pacote para o build de desenvolvimento, com avisos e checagens que não
  // servem em produção. No build, usamos o de produção, que é menor (#58).
  resolve:
    command === 'build'
      ? { alias: [{ find: /^react-router$/, replacement: reactRouterDeProducao() }] }
      : undefined,
  plugins: [
    pluginSoPesosUsados(),
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      // script-defer evita inline script no index.html (CSP default-src 'self' em docs/app-web.md).
      injectRegister: 'script-defer',
      includeAssets: ['icon.svg', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png'],
      manifest: {
        name: 'Bula Clara',
        short_name: 'Bula Clara',
        description: 'Explica a bula oficial da ANVISA com palavras simples.',
        lang: 'pt-BR',
        start_url: '/',
        scope: '/',
        display: 'standalone',
        theme_color: '#1351B4',
        background_color: '#FFFFFF',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
          { src: '/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // Cache só do shell estático. Não há runtimeCaching de propósito: nenhuma resposta, ficha
        // ou lista de /api entra no cache do service worker (docs/app-web.md, regra 5).
        globPatterns: ['**/*.{js,css,html,woff2,woff,svg,png,ico,webmanifest}'],
        navigateFallback: '/index.html',
        navigateFallbackDenylist: [/^\/api\//],
        cleanupOutdatedCaches: true,
        clientsClaim: true,
        skipWaiting: true,
      },
    }),
  ],
  server: { proxy },
  preview: { proxy },
}));
