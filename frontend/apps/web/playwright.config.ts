import { defineConfig, devices } from '@playwright/test';

// As telas, contra o build servido pelo vite preview (o que vai para a pessoa), com o /api interceptado
// pelos cenários gravados. O fluxo contra a API de verdade fica em playwright.ponta-a-ponta.config.ts.
export default defineConfig({
  testDir: './e2e',
  testIgnore: 'ponta-a-ponta/**',
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: 'http://127.0.0.1:4173', locale: 'pt-BR' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } } }],
  webServer: {
    command: 'pnpm build && pnpm preview --host 127.0.0.1 --port 4173 --strictPort',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
