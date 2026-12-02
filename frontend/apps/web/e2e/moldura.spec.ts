import { expect, test } from '@playwright/test';
import { conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

const TELAS = [
  { caminho: '/', titulo: 'Tire sua dúvida sobre um remédio' },
  { caminho: '/meus-remedios', titulo: 'Meus remédios' },
  { caminho: '/sobre', titulo: 'Sobre o Bula Clara' },
];

for (const tela of TELAS) {
  for (const situacao of SITUACOES) {
    test(`${tela.caminho}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page);
      await page.goto(tela.caminho);
      await expect(page.getByRole('heading', { level: 1, name: tela.titulo })).toBeVisible();
      await expect(page.getByText('Versão de teste')).toBeVisible();
      await conferirAcessibilidade(page);
    });
  }
}

test('a faixa de teste some com LLM e bulas de verdade', async ({ page }) => {
  await page.route('**/api/saude', (rota) =>
    rota.fulfill({ json: { ok: true, llm: 'ollama:qwen2.5:1.5b', dados_de_exemplo: false, aviso_legal: 'x', contatos_de_emergencia: [] } }),
  );
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText('Versão de teste')).toBeHidden();
});

test('o A+ fica guardado depois de recarregar', async ({ page }) => {
  await usarApi(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Aumentar o texto, agora em 100%' }).click();
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-escala', '120');
  await expect(page.getByRole('button', { name: 'Aumentar o texto, agora em 120%' })).toBeVisible();
});
