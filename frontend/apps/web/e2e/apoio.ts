import AxeBuilder from '@axe-core/playwright';
import { expect, type Page, type Route } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export function cenario(nome: string): unknown {
  return JSON.parse(readFileSync(fileURLToPath(new URL(`./cenarios/${nome}.json`, import.meta.url)), 'utf-8'));
}

export interface Api {
  /** Cenário do /perguntar, ou uma função para respostas especiais (erro, demora). */
  perguntar?: string | ((rota: Route) => Promise<void>);
  /** Cenário do /saude. Padrão: "saude" (LLM mock e dados de exemplo, com a faixa de teste). */
  saude?: string;
}

/** Os remédios de `GET /medicamentos` nos testes de tela: os quatro das bulas de exemplo. */
export const REMEDIOS_DA_BASE = [
  { id: 'ibuprofeno', nome: 'Ibuprofeno' },
  { id: 'losartana', nome: 'Losartana' },
  { id: 'paracetamol', nome: 'Paracetamol' },
  { id: 'varfarina', nome: 'Varfarina' },
];

/** Intercepta o /api com os cenários gravados. Nenhum teste de tela fala com a API de verdade. */
export async function usarApi(page: Page, { perguntar, saude = 'saude' }: Api = {}) {
  await page.route('**/api/saude', (rota) => rota.fulfill({ json: cenario(saude) }));
  // A lista da base, para a busca de Meus remédios. Só a lista: a ficha (/medicamentos/{id}) não entra aqui.
  await page.route('**/api/medicamentos', (rota) => rota.fulfill({ json: REMEDIOS_DA_BASE }));
  await page.route('**/api/perguntar', async (rota) => {
    if (typeof perguntar === 'function') return perguntar(rota);
    if (perguntar) return rota.fulfill({ json: cenario(perguntar) });
    return rota.abort();
  });
}

/** As quatro situações de toda tela (regra 7). */
export const SITUACOES: { nome: string; preparar: (page: Page) => Promise<unknown> }[] = [
  { nome: 'texto em 100%', preparar: async () => undefined },
  {
    nome: 'texto em 140%',
    preparar: (page) => page.addInitScript(() => localStorage.setItem('bula-clara:escala', '140')),
  },
  {
    nome: 'alto contraste',
    preparar: (page) => page.addInitScript(() => localStorage.setItem('bula-clara:contraste', 'alto')),
  },
  { nome: '320px de largura', preparar: (page) => page.setViewportSize({ width: 320, height: 720 }) },
];

type Violacoes = Awaited<ReturnType<AxeBuilder['analyze']>>['violations'];

// O "A+" é texto simbólico (exceção do WCAG 2.5.3); ver packages/ui/src/components/TextSizeButton/TextSizeButton.mdx.
// Só ele sai da regra: qualquer outro nome que não bate com o texto visível continua falhando.
const NOME_DO_A_MAIS = /aria-label="(Aumentar o texto|Voltar o texto)/;

function semAExcecaoDoAMais(violacoes: Violacoes): Violacoes {
  return violacoes
    .map((violacao) =>
      violacao.id === 'label-content-name-mismatch'
        ? { ...violacao, nodes: violacao.nodes.filter((no) => !NOME_DO_A_MAIS.test(no.html)) }
        : violacao,
    )
    .filter((violacao) => violacao.nodes.length > 0);
}

/** axe nas regras WCAG 2.2 AA e nenhuma rolagem lateral. */
export async function conferirAcessibilidade(page: Page) {
  // A caixa de pergunta do rodapé é sticky e fica no fluxo: o que ela cobre na posição atual aparece inteiro
  // rolando a página, e o foco do teclado não para atrás dela (scroll-padding, WCAG 2.4.11, ver foco.spec.ts).
  // Por isso o axe roda no fim da página, onde o rodapé não cobre nada. Todas as regras continuam ligadas.
  await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  const resultado = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(semAExcecaoDoAMais(resultado.violations)).toEqual([]);
  const rolaDeLado = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(rolaDeLado).toBe(false);
}
