import { defineConfig, devices } from '@playwright/test';

// Sobe a API com as bulas de exemplo e o LLM mock, e o app no preview, e faz o fluxo de verdade.
const raiz = '../../..';
const python = process.env.PYTHON ?? 'python3';

export default defineConfig({
  testDir: './e2e/ponta-a-ponta',
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: 'http://127.0.0.1:4174', locale: 'pt-BR' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } } }],
  webServer: [
    {
      command:
        `cd ${raiz} && ${python} scripts/dados_de_exemplo.py data/exemplo-e2e && ` +
        `BULA_DADOS=data/exemplo-e2e BULA_LLM=mock BULA_RECUPERADOR=tfidf BULA_LIMITE_POR_IP=0 ` +
        `${python} -m uvicorn bula_clara.api:app --host 127.0.0.1 --port 8000`,
      url: 'http://127.0.0.1:8000/saude',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: 'pnpm build && pnpm preview --host 127.0.0.1 --port 4174 --strictPort',
      url: 'http://127.0.0.1:4174',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
