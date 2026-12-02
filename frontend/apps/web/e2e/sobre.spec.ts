import { expect, test } from '@playwright/test';
import { conferirAcessibilidade, usarApi } from './apoio';

// Sobre (#48). O axe nas quatro situações já roda em moldura.spec.ts; aqui, o interruptor de contraste.
test('o alto contraste liga pelo interruptor, passa no axe e fica guardado depois de recarregar', async ({ page }) => {
  await usarApi(page);
  await page.goto('/sobre');
  const interruptor = page.getByRole('switch', { name: 'Alto contraste' });
  // O <input role="switch"> do React Aria fica visualmente escondido (1 px, clip) e o <label> é display:contents:
  // o clique do Playwright não acha onde clicar e espera até o timeout. Liga pelo teclado, como um leitor de tela.
  await interruptor.focus();
  await page.keyboard.press('Space');
  await expect(page.locator('html')).toHaveAttribute('data-contraste', 'alto');
  await conferirAcessibilidade(page);
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-contraste', 'alto');
  await expect(page.getByRole('switch', { name: 'Alto contraste' })).toBeChecked();
});

test('o aviso legal é o do /saude', async ({ page }) => {
  await usarApi(page);
  await page.goto('/sobre');
  await expect(page.getByText(/Projeto acadêmico\. Não substitui médico ou farmacêutico\./)).toBeVisible();
});
