import { expect, test, type Page } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

// Foto da caixa e pergunta por voz (#49). A câmera e o microfone são simulados dentro da página
// (um canvas desenhado e um tom de áudio), e o /ler-caixa e o /transcrever são interceptados com
// respostas gravadas. Nada pede permissão de verdade nem fala com a API.

const LEITURA = {
  medicamento: { id: 'losartana', nome: 'Losartana' },
  candidatos: [],
  concentracoes: ['50mg'],
  fora_da_base: false,
  mensagem: 'Identifiquei na foto: losartana (50mg).',
};
const TRANSCRICAO = { texto: 'Posso tomar ibuprofeno com losartana?', duracao_s: 3.2 };

/** Câmera e microfone falsos. `negar`: o navegador recusa a permissão (NotAllowedError). */
async function simularMidia(page: Page, modo: 'permitir' | 'negar' = 'permitir') {
  await page.addInitScript((negar) => {
    const midia = navigator.mediaDevices;
    midia.getUserMedia = async (pedido?: MediaStreamConstraints) => {
      if (negar) throw new DOMException('Permissão negada', 'NotAllowedError');
      if (pedido?.video) {
        const canvas = document.createElement('canvas');
        canvas.width = 640;
        canvas.height = 480;
        const desenho = canvas.getContext('2d');
        if (!desenho) throw new DOMException('Sem canvas', 'NotFoundError');
        const pintar = () => {
          desenho.fillStyle = '#fff';
          desenho.fillRect(0, 0, 640, 480);
          desenho.fillStyle = '#000';
          desenho.font = 'bold 64px sans-serif';
          desenho.fillText('LOSARTANA', 120, 260);
          requestAnimationFrame(pintar);
        };
        pintar();
        return canvas.captureStream(15);
      }
      const contexto = new AudioContext();
      const tom = contexto.createOscillator();
      const destino = contexto.createMediaStreamDestination();
      tom.connect(destino);
      tom.start();
      return destino.stream;
    };
  }, modo === 'negar');
}

async function usarCaptura(page: Page) {
  await page.route('**/api/ler-caixa', (rota) => rota.fulfill({ json: LEITURA }));
  await page.route('**/api/transcrever', (rota) => rota.fulfill({ json: TRANSCRICAO }));
}

/** Registra cada pergunta que chega no /perguntar (para conferir que só o "sim" pergunta). */
async function contarPerguntas(page: Page) {
  const perguntas: string[] = [];
  await usarApi(page, {
    perguntar: async (rota) => {
      perguntas.push((rota.request().postDataJSON() as { pergunta: string }).pergunta);
      await rota.fulfill({ json: cenario('interacao') });
    },
  });
  return perguntas;
}

async function fotografar(page: Page) {
  await page.getByRole('button', { name: 'Fotografar a caixa' }).click();
  const tirar = page.getByRole('button', { name: 'Tirar foto' });
  await expect(tirar).toBeEnabled();
  await tirar.click();
  return page.getByRole('dialog', { name: 'Losartana 50mg' });
}

async function gravar(page: Page) {
  await page.getByRole('button', { name: 'Perguntar falando' }).click();
  await page.getByRole('button', { name: 'Parar de gravar' }).click();
  return page.getByRole('dialog', { name: '“Posso tomar ibuprofeno com losartana?”' });
}

test('foto: só o "sim" pergunta, e a pergunta é sobre o remédio lido', async ({ page }) => {
  await simularMidia(page);
  await usarCaptura(page);
  const perguntas = await contarPerguntas(page);
  await page.goto('/');
  const folha = await fotografar(page);
  await expect(folha).toBeVisible();
  expect(perguntas).toEqual([]);
  await folha.getByRole('button', { name: 'Sim, perguntar sobre ele' }).click();
  await expect(page).toHaveURL(/\/resposta$/);
  expect(perguntas).toEqual(['Para que serve losartana?']);
});

test('foto: "Não, vou digitar o nome" volta com o foco na caixa de pergunta, sem perguntar', async ({ page }) => {
  await simularMidia(page);
  await usarCaptura(page);
  const perguntas = await contarPerguntas(page);
  await page.goto('/');
  const folha = await fotografar(page);
  await folha.getByRole('button', { name: 'Não, vou digitar o nome' }).click();
  await expect(page.getByRole('textbox', { name: 'Sua pergunta' })).toBeFocused();
  await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
  expect(perguntas).toEqual([]);
});

test('voz: só o "sim" pergunta, com o texto confirmado', async ({ page }) => {
  await simularMidia(page);
  await usarCaptura(page);
  const perguntas = await contarPerguntas(page);
  await page.goto('/');
  const folha = await gravar(page);
  await expect(folha).toBeVisible();
  expect(perguntas).toEqual([]);
  await folha.getByRole('button', { name: 'Sim, perguntar' }).click();
  await expect(page).toHaveURL(/\/resposta$/);
  expect(perguntas).toEqual(['Posso tomar ibuprofeno com losartana?']);
});

test('a foto e o áudio vão só para a API: nada fica no armazenamento nem na URL', async ({ page }) => {
  await simularMidia(page);
  await usarCaptura(page);
  await contarPerguntas(page);
  await page.goto('/');
  await (await fotografar(page)).getByRole('button', { name: 'Não, vou digitar o nome' }).click();
  await (await gravar(page)).getByRole('button', { name: 'Não, vou escrever' }).click();
  const guardado = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }));
  expect(guardado).not.toMatch(/losartana|ibuprofeno/i);
  expect(page.url()).not.toMatch(/losartana|ibuprofeno/i);
});

test('áudio que a API não consegue ler (422): oferece gravar de novo, sem perguntar', async ({ page }) => {
  await simularMidia(page);
  await page.route('**/api/transcrever', (rota) => rota.fulfill({ status: 422, json: { detail: 'Não consegui ler o áudio' } }));
  const perguntas = await contarPerguntas(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Perguntar falando' }).click();
  await page.getByRole('button', { name: 'Parar de gravar' }).click();
  const folha = page.getByRole('dialog', { name: 'Não consegui entender a gravação' });
  await expect(folha).toBeVisible();
  await expect(page.getByText('Não consegui montar a resposta com segurança')).toHaveCount(0);
  await folha.getByRole('button', { name: 'Gravar de novo' }).click();
  await expect(page.getByRole('button', { name: 'Parar de gravar' })).toBeVisible();
  expect(perguntas).toEqual([]);
});

for (const [nome, botao, aviso] of [
  ['câmera', 'Fotografar a caixa', 'A câmera está bloqueada para o Bula Clara'],
  ['microfone', 'Perguntar falando', 'O microfone está bloqueado para o Bula Clara'],
] as const) {
  test(`${nome} negado: mostra o erro e a pessoa continua podendo digitar`, async ({ page }) => {
    await simularMidia(page, 'negar');
    await usarApi(page);
    await page.goto('/');
    await page.getByRole('button', { name: botao }).click();
    await expect(page.getByText(aviso)).toBeVisible();
    await conferirAcessibilidade(page);
    await page.getByRole('button', { name: nome === 'câmera' ? 'Digitar o nome' : 'Escrever a pergunta' }).click();
    await expect(page.getByRole('textbox', { name: 'Sua pergunta' })).toBeFocused();
  });
}

/** Espera a folha terminar de subir: no meio da animação, as cores ainda estão misturadas com o véu. */
async function esperarAFolhaParar(page: Page) {
  await expect(page.locator('[data-entering], [data-exiting]')).toHaveCount(0);
}

// As duas folhas de confirmação nas quatro situações (regra 7).
for (const situacao of SITUACOES) {
  test(`folhas de confirmação da foto e da voz, ${situacao.nome}: passam no axe`, async ({ page }) => {
    await situacao.preparar(page);
    await simularMidia(page);
    await usarCaptura(page);
    await usarApi(page);
    await page.goto('/');
    const folhaDaFoto = await fotografar(page);
    await expect(folhaDaFoto).toBeVisible();
    await esperarAFolhaParar(page);
    await conferirAcessibilidade(page);
    await folhaDaFoto.getByRole('button', { name: 'Não, vou digitar o nome' }).click();
    const folhaDaVoz = await gravar(page);
    await expect(folhaDaVoz).toBeVisible();
    await esperarAFolhaParar(page);
    await conferirAcessibilidade(page);
  });
}

// #66: num iPhone, com a faixa "Versão de teste" em cima, "Tirar foto" ficava pela metade no pé da tela.
// O visor encolhe para o botão caber inteiro sem rolar, em 100% e em 140%.
for (const escala of ['100', '140']) {
  test(`foto: "Tirar foto" aparece inteiro sem rolar num iPhone, texto em ${escala}%`, async ({ page }) => {
    await page.setViewportSize({ width: 402, height: 750 });
    await page.addInitScript((e) => localStorage.setItem('bula-clara:escala', e), escala);
    await simularMidia(page);
    await usarApi(page);
    await page.goto('/');
    await page.getByRole('button', { name: 'Fotografar a caixa' }).click();
    const tirar = page.getByRole('button', { name: 'Tirar foto' });
    await expect(tirar).toBeEnabled();
    await expect(tirar).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
  });
}

