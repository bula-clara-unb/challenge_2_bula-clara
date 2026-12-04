import { expect, test } from '@playwright/test';

test('pergunta e recebe a resposta da API de verdade', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Versão de teste')).toBeVisible();
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused({ timeout: 30_000 });
  await expect(page.getByRole('heading', { name: /Ibuprofeno e losartana|Losartana e ibuprofeno/ })).toBeVisible();
  await expect(page.getByText('Projeto acadêmico.', { exact: false })).toBeVisible();
});

test('"tomei a cartela toda" mostra a emergência', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Tomei a cartela toda de paracetamol');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1, name: 'Isso pode ser uma emergência' })).toBeFocused({
    timeout: 30_000,
  });
  await expect(page.getByRole('link', { name: /192/ }).first()).toBeVisible();
});

test('o pedido de mudança de dose é bloqueado', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Isso só o médico pode orientar' })).toBeFocused({
    timeout: 30_000,
  });
});
