import { expect, test, type Page } from '@playwright/test';
import { conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

async function esperarServiceWorker(page: Page) {
  await page.evaluate(async () => {
    await navigator.serviceWorker.ready;
    if (navigator.serviceWorker.controller) return;
    await new Promise<void>((resolve) => {
      navigator.serviceWorker.addEventListener('controllerchange', () => resolve(), { once: true });
    });
  });
}

test('manifest tem nome "Bula Clara", cor #1351B4 e ícones acessíveis', async ({ request }) => {
  const resposta = await request.get('/manifest.webmanifest');
  expect(resposta.ok()).toBe(true);
  const manifest = (await resposta.json()) as {
    name?: string;
    short_name?: string;
    theme_color?: string;
    icons?: { src: string }[];
  };
  expect(manifest.name).toBe('Bula Clara');
  expect(manifest.short_name).toBe('Bula Clara');
  expect(manifest.theme_color).toBe('#1351B4');
  expect(manifest.icons?.length).toBeGreaterThanOrEqual(2);
  for (const icone of manifest.icons ?? []) {
    const resIcone = await request.get(icone.src);
    expect(resIcone.ok()).toBe(true);
  }
});

test('com a rede derrubada, abre do cache, mostra tela sem conexão e "Tentar de novo" volta a funcionar', async ({
  page,
  context,
}) => {
  await usarApi(page, { perguntar: 'sem-interacao' });
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
  await esperarServiceWorker(page);

  try {
    await context.setOffline(true);
    await page.reload();

    await expect(page.getByText('Sem conexão: preciso da internet para ler a bula.')).toBeVisible();
    await expect(page.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeVisible();
    const botao = page.getByRole('button', { name: 'Tentar de novo' });
    await expect(botao).toBeVisible();

    // Ainda sem rede: clicar em "Tentar de novo" mantém a tela sem conexão.
    await botao.click();
    await expect(page.getByText('Sem conexão: preciso da internet para ler a bula.')).toBeVisible();

    await context.setOffline(false);
    await botao.click();

    await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
    await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Para que serve a losartana?');
    await page.keyboard.press('Enter');
    await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  } finally {
    await context.setOffline(false);
  }
});

test('nenhuma chamada de /api fica no cache do service worker', async ({ page }) => {
  await usarApi(page, { perguntar: 'sem-interacao' });
  await page.goto('/');
  await esperarServiceWorker(page);

  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Para que serve a losartana?');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();

  await page.getByRole('link', { name: 'Meus remédios' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Meus remédios' })).toBeVisible();

  const urlsEmCache = await page.evaluate(async () => {
    const nomes = await caches.keys();
    const urls: string[] = [];
    for (const nome of nomes) {
      const cache = await caches.open(nome);
      const requisicoes = await cache.keys();
      for (const req of requisicoes) urls.push(req.url);
    }
    return urls;
  });

  expect(urlsEmCache.length).toBeGreaterThan(0);
  expect(urlsEmCache.some((u) => u.includes('/index.html') || u.endsWith('.js'))).toBe(true);
  expect(urlsEmCache.filter((u) => new URL(u).pathname.startsWith('/api'))).toEqual([]);
});

for (const situacao of SITUACOES) {
  test(`tela sem conexão, ${situacao.nome}: passa no axe`, async ({ page, context }) => {
    await situacao.preparar(page);
    await usarApi(page);
    await page.goto('/');
    await esperarServiceWorker(page);

    try {
      await context.setOffline(true);
      await page.reload();
      await expect(page.getByText('Sem conexão: preciso da internet para ler a bula.')).toBeVisible();
      await conferirAcessibilidade(page);
    } finally {
      await context.setOffline(false);
    }
  });
}
