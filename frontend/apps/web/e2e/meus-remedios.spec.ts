import { expect, test, type Locator } from '@playwright/test';
import { conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

// Meus remédios (#47): a tela com a lista preenchida e o interruptor ligado, nas quatro situações (regra 7).
for (const situacao of SITUACOES) {
  test(`Meus remédios com a lista e o interruptor ligado, ${situacao.nome}: passa no axe`, async ({ page }) => {
    await situacao.preparar(page);
    await usarApi(page);
    await page.goto('/meus-remedios');
    const busca = page.getByRole('combobox', { name: 'Adicionar remédio' });
    await busca.fill('losar');
    await page.getByRole('option', { name: 'Losartana' }).click();
    await ligarPeloTeclado(page.getByRole('switch', { name: 'Lembrar neste aparelho' }));
    await expect(page.getByRole('list', { name: 'Remédios da lista' })).toContainText('Losartana');
    await conferirAcessibilidade(page);
  });
}

// O <input role="switch"> do React Aria fica visualmente escondido (1 px, clip) e o <label> é display:contents:
// o clique do Playwright não acha onde clicar. Liga pelo teclado, como um leitor de tela.
async function ligarPeloTeclado(interruptor: Locator) {
  await interruptor.focus();
  await interruptor.press('Space');
}

test('com o interruptor ligado, a lista sobrevive a fechar e abrir; desligado, não', async ({ page }) => {
  await usarApi(page);
  await page.goto('/meus-remedios');
  await page.getByRole('combobox', { name: 'Adicionar remédio' }).fill('varf');
  await page.getByRole('option', { name: 'Varfarina' }).click();
  await ligarPeloTeclado(page.getByRole('switch', { name: 'Lembrar neste aparelho' }));
  expect(await page.evaluate(() => localStorage.getItem('bula-clara:remedios'))).toBe('["Varfarina"]');
  await ligarPeloTeclado(page.getByRole('switch', { name: 'Lembrar neste aparelho' }));
  expect(await page.evaluate(() => localStorage.getItem('bula-clara:remedios'))).toBeNull();
});

test('"Apagar tudo" limpa a lista e confirma com o Toast', async ({ page }) => {
  await usarApi(page);
  await page.addInitScript(() => sessionStorage.setItem('bula-clara:remedios', '["Losartana"]'));
  await page.goto('/meus-remedios');
  await page.getByRole('button', { name: 'Apagar tudo' }).click();
  await expect(page.getByText('Nenhum remédio na lista.')).toBeVisible();
  await expect(page.getByText('Lista apagada deste aparelho.')).toBeVisible();
  expect(await page.evaluate(() => sessionStorage.getItem('bula-clara:remedios'))).toBeNull();
});

test('o remédio da lista vai junto com a próxima pergunta', async ({ page }) => {
  let enviado: unknown;
  await usarApi(page, {
    perguntar: async (rota) => {
      enviado = rota.request().postDataJSON();
      await rota.abort();
    },
  });
  await page.goto('/meus-remedios');
  await page.getByRole('combobox', { name: 'Adicionar remédio' }).fill('ibup');
  await page.getByRole('option', { name: 'Ibuprofeno' }).click();
  await page.getByRole('link', { name: 'Perguntar' }).click();
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect.poll(() => enviado).toMatchObject({ medicamentos_em_uso: ['Ibuprofeno'] });
});
