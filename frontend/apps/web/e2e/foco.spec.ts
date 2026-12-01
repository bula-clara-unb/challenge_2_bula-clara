import { expect, test } from '@playwright/test';
import { SITUACOES, usarApi } from './apoio';

// WCAG 2.4.11: com o texto em 140%, o "Ouvir resposta" nasce embaixo da caixa de pergunta grudada no rodapé.
// Chegando nele pelo teclado, a página tem que rolar até ele ficar à vista, acima da caixa.
test('com o texto em 140%, o foco no teclado não fica atrás da caixa de pergunta', async ({ page }) => {
  const texto140 = SITUACOES.find((situacao) => situacao.nome === 'texto em 140%');
  await texto140?.preparar(page);
  expect(texto140).toBeDefined();
  await usarApi(page, { perguntar: 'aviso-de-dose' });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  const ouvir = page.getByRole('button', { name: 'Ouvir resposta' });
  for (let i = 0; i < 10 && !(await ouvir.evaluate((el) => el === document.activeElement)); i++) {
    await page.keyboard.press('Tab');
  }
  await expect(ouvir).toBeFocused();
  const rodape = page.locator('div.sticky').filter({ has: page.getByRole('navigation', { name: 'Principal' }) });
  await expect
    .poll(async () => {
      const [botao, caixa] = await Promise.all([ouvir.boundingBox(), rodape.boundingBox()]);
      return botao && caixa ? botao.y + botao.height <= caixa.y : false;
    })
    .toBe(true);
});
