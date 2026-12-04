import { expect, test } from '@playwright/test';
import { usarApi } from './apoio';

test('o exemplo pergunta e a resposta chega com o foco na frase', async ({ page }) => {
  await usarApi(page, { perguntar: 'interacao' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page).toHaveURL(/\/resposta$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});

test('só o teclado basta para perguntar', async ({ page }) => {
  await usarApi(page, { perguntar: 'sem-interacao' });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Para que serve a losartana?');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});

test('recarregar na resposta volta ao início', async ({ page }) => {
  await usarApi(page, { perguntar: 'interacao' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  await page.reload();
  await expect(page).toHaveURL(/\/$/);
});
