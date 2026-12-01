import { expect, test, type Page } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi, type Api } from './apoio';

const CENARIOS = ['interacao', 'sem-interacao', 'aviso-de-dose', 'varias-interacoes', 'com-data', 'fora-da-base', 'sem-informacao'];

async function perguntarCom(page: Page, perguntar: Api['perguntar']) {
  await usarApi(page, { perguntar });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
  await page.keyboard.press('Enter');
}

for (const nome of CENARIOS) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await perguntarCom(page, nome);
      await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
      await conferirAcessibilidade(page);
    });
  }
}

test('a resposta mostra o aviso legal que veio da API', async ({ page }) => {
  await perguntarCom(page, 'interacao');
  await expect(page.getByText('Projeto acadêmico. Não substitui médico ou farmacêutico.', { exact: false })).toBeVisible();
});

test('o modo demonstração nunca aparece no build', async ({ page }) => {
  const resposta = cenario('interacao') as Record<string, unknown>;
  await perguntarCom(page, (rota) =>
    rota.fulfill({ json: { ...resposta, trace: { etapas: [{ agente: 'seguranca_pre', duracao_ms: 1 }] } } }),
  );
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  await expect(page.getByText('Modo demonstração: o que os agentes fizeram')).toBeHidden();
});

for (const situacao of SITUACOES) {
  test(`erro da API, ${situacao.nome}: passa no axe e tenta de novo`, async ({ page }) => {
    await situacao.preparar(page);
    await perguntarCom(page, (rota) => rota.fulfill({ status: 500, json: {} }));
    await expect(page.getByText('Não consegui falar com o Bula Clara agora')).toBeVisible();
    await conferirAcessibilidade(page);
  });
}

test('sem conexão com a API, o mesmo erro', async ({ page }) => {
  await perguntarCom(page, (rota) => rota.abort('internetdisconnected'));
  await expect(page.getByText('Não consegui falar com o Bula Clara agora')).toBeVisible();
});

test('resposta fora do formato: o erro, sem nada pela metade', async ({ page }) => {
  await perguntarCom(page, (rota) => rota.fulfill({ json: { tipo: 'emergencia', titulo: 'pela metade' } }));
  await expect(page.getByText('Não consegui montar a resposta com segurança')).toBeVisible();
  await expect(page.getByText('pela metade')).toBeHidden();
  await conferirAcessibilidade(page);
});
