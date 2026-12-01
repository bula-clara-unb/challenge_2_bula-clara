import { expect, test } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

for (const nome of ['emergencia-intoxicacao', 'emergencia-autolesao']) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page, { perguntar: nome });
      await page.goto('/');
      await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
      await page.keyboard.press('Enter');
      const dado = cenario(nome) as { titulo: string };
      await expect(page.getByRole('heading', { level: 1, name: dado.titulo })).toBeFocused();
      await expect(page.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeHidden();
      await expect(page.getByRole('textbox')).toBeHidden();
      await conferirAcessibilidade(page);
    });
  }
}
