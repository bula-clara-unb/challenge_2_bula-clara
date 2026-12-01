import { expect, test } from '@playwright/test';
import { SITUACOES, usarApi } from './apoio';

// WCAG 2.4.11: com o texto em 140%, boa parte da resposta nasce embaixo da caixa de pergunta grudada no
// rodapé. Andando pela resposta com Tab, cada item focado tem que ficar à vista, acima da caixa.
// Passa por todos os itens do <main>, e não por um botão específico: o "Ouvir resposta" só aparece
// quando o aparelho tem voz em português, o que não acontece no Linux do CI.
test('com o texto em 140%, o foco no teclado nunca fica atrás da caixa de pergunta', async ({ page }) => {
  const texto140 = SITUACOES.find((situacao) => situacao.nome === 'texto em 140%');
  expect(texto140).toBeDefined();
  await texto140?.preparar(page);
  await usarApi(page, { perguntar: 'aviso-de-dose' });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();

  const rodape = page.locator('div.sticky').filter({ has: page.getByRole('navigation', { name: 'Principal' }) });
  let conferidos = 0;
  for (let i = 0; i < 40; i++) {
    await page.keyboard.press('Tab');
    const dentroDoConteudo = await page.evaluate(
      () => document.getElementById('conteudo')?.contains(document.activeElement) ?? false,
    );
    if (!dentroDoConteudo) break;
    const focado = page.locator(':focus');
    await expect
      .poll(async () => {
        const [item, caixa] = await Promise.all([focado.boundingBox(), rodape.boundingBox()]);
        return item && caixa ? item.y + item.height <= caixa.y + 1 : false;
      })
      .toBe(true);
    conferidos++;
  }
  // A resposta com aviso tem pelo menos "Como chegamos nesta resposta" e as sugestões de Perguntar mais.
  expect(conferidos).toBeGreaterThanOrEqual(2);
});
