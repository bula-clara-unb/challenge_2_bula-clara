import { expect, test } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

for (const nome of ['bloqueio-dose', 'bloqueio-grupo']) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page, { perguntar: nome });
      await page.goto('/');
      await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
      const dado = cenario(nome) as { titulo: string };
      await expect(page.getByRole('heading', { level: 1, name: dado.titulo })).toBeFocused();
      await conferirAcessibilidade(page);
    });
  }
}

test('"Fazer outra pergunta" volta ao início', async ({ page }) => {
  await usarApi(page, { perguntar: 'bloqueio-dose' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
  await page.getByRole('button', { name: 'Fazer outra pergunta' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
});
