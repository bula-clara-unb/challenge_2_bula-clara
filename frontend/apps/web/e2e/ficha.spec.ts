import { expect, test, type Page } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

// Ficha do remédio (#46). Chega-se a ela pelo chip [1] da resposta "interacao" (Losartana, seção 4).
async function abrirFichaPeloChip(page: Page) {
  await usarApi(page, { perguntar: 'interacao' });
  await page.route('**/api/medicamentos/losartana', (rota) => rota.fulfill({ json: cenario('ficha-losartana') }));
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Posso tomar ibuprofeno com losartana?');
  await page.keyboard.press('Enter');
  await page.getByRole('button', { name: /\[1\] Na bula: Losartana · seção 4/ }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Losartana' })).toBeFocused();
  await expect(page.getByRole('button', { name: '4. O que devo saber antes de usar?' })).toHaveAttribute('aria-expanded', 'true');
}

for (const situacao of SITUACOES) {
  test(`ficha, ${situacao.nome}: passa no axe`, async ({ page }) => {
    await situacao.preparar(page);
    await abrirFichaPeloChip(page);
    await expect(page.getByText('Citado na sua resposta')).toBeVisible();
    await conferirAcessibilidade(page);
  });
}

test('a frase citada aparece destacada na seção, e o nome do remédio não vai na URL nem no título', async ({ page }) => {
  await abrirFichaPeloChip(page);
  await expect(page.locator('mark')).toHaveText('“Anti-inflamatórios como ibuprofeno podem diminuir o efeito da losartana de teste.”');
  expect(new URL(page.url()).pathname).toBe('/remedio');
  expect(page.url()).not.toMatch(/losartana/i);
  await expect(page).toHaveTitle('Bula Clara · Ficha do remédio');
  const estado = await page.evaluate(() => JSON.stringify(history.state));
  expect(estado).not.toMatch(/losartana|anti-inflamat/i);
});

test('recarregar na ficha volta para o início, sem mensagem de erro', async ({ page }) => {
  await abrirFichaPeloChip(page);
  await page.reload();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
  await expect(page.getByRole('alert')).toHaveCount(0);
});

test('"Voltar" leva de volta à resposta', async ({ page }) => {
  await abrirFichaPeloChip(page);
  await page.getByRole('button', { name: 'Voltar' }).click();
  await expect(page).toHaveURL(/\/resposta$/);
  await expect(page.getByRole('button', { name: /\[1\] Na bula: Losartana · seção 4/ })).toBeVisible();
});
