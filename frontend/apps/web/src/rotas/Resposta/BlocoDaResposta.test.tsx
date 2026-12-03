import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import aviso from '../../../e2e/cenarios/aviso-de-dose.json';
import comData from '../../../e2e/cenarios/com-data.json';
import interacao from '../../../e2e/cenarios/interacao.json';
import variasInteracoes from '../../../e2e/cenarios/varias-interacoes.json';
import { esquemaResposta, type RespostaNormal } from '../../dados';
import { BlocoDaResposta, textoParaOuvir } from './BlocoDaResposta';

function normal(cenario: unknown): RespostaNormal {
  const r = esquemaResposta.parse(cenario);
  if (r.tipo !== 'resposta') throw new Error('cenário não é resposta normal');
  return r;
}

function montar(resposta: RespostaNormal) {
  render(<BlocoDaResposta pergunta="Posso tomar ibuprofeno com losartana?" resposta={resposta} onPerguntar={vi.fn()} onAbrirFonte={vi.fn()} />);
}

describe('BlocoDaResposta', () => {
  afterEach(() => vi.unstubAllEnvs());

  it('as camadas aparecem na ordem da página Padrões', () => {
    montar(normal(interacao));
    const ordem = [
      screen.getByText('Sua pergunta'),
      screen.getByRole('heading', { level: 1 }),
      screen.getAllByRole('heading', { level: 2 })[0],
      screen.getByRole('button', { name: /\[1\] Na bula: Losartana · seção 4/ }),
      screen.getByText(/Bula oficial ANVISA/),
      screen.getByText('Perguntar mais'),
      screen.getByText(interacao.aviso_legal),
    ];
    for (let i = 1; i < ordem.length; i++) {
      const antes = ordem[i - 1] as Node;
      expect(antes.compareDocumentPosition(ordem[i] as Node) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  it('um chip por trecho citado, que manda remédio, seção e a frase da citação', async () => {
    const onAbrirFonte = vi.fn();
    render(<BlocoDaResposta pergunta="?" resposta={normal(interacao)} onPerguntar={vi.fn()} onAbrirFonte={onAbrirFonte} />);
    expect(screen.getAllByRole('button', { name: /Na bula:/ })).toHaveLength(interacao.trechos.length);
    await userEvent.click(screen.getByRole('button', { name: /\[2\] Na bula: Ibuprofeno · seção 4/ }));
    expect(onAbrirFonte).toHaveBeenCalledWith({
      medicamento: 'Ibuprofeno',
      secao: 4,
      frase: 'O uso com anti-hipertensivos pode reduzir o efeito desses medicamentos de teste.',
    });
  });

  it('a interação usa o título do nível certo, com a frase da bula', () => {
    montar(normal(interacao));
    expect(screen.getByRole('heading', { name: /a bula pede cuidado com essa combinação/ })).toBeInTheDocument();
    // A frase também aparece na explicação; aqui interessa a citação da bula, entre aspas, no destaque.
    expect(screen.getByText(`“${interacao.interacoes[0]?.evidencia?.frase ?? ''}”`)).toBeInTheDocument();
  });

  it('várias interações: as com frase primeiro, a "não fala" por último', () => {
    montar(normal(variasInteracoes));
    const titulos = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent ?? '');
    const indice = (trecho: string) => titulos.findIndex((t) => t.includes(trecho));
    expect(indice('não usar junto')).toBeGreaterThanOrEqual(0);
    expect(indice('não fala dessa combinação')).toBeGreaterThan(indice('pede cuidado'));
  });

  it('os avisos ficam logo abaixo da frase-resposta', () => {
    const r = normal(aviso);
    montar(r);
    const avisoNaTela = screen.getByText(r.avisos[0] ?? '');
    const frase = screen.getByRole('heading', { level: 1 });
    expect(frase.compareDocumentPosition(avisoNaTela) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('o texto lido inclui os avisos, logo depois da frase-resposta', () => {
    const r = normal(aviso);
    const texto = textoParaOuvir(r);
    expect(r.avisos[0]).toBeTruthy();
    expect(texto).toContain(r.avisos[0]);
    expect(texto.indexOf(r.avisos[0] ?? '')).toBe(r.frase_resposta.length + 1);
  });

  it('o selo mostra a data quando a bula tem', () => {
    montar(normal(comData));
    expect(screen.getByText(/versão de 03\/2025/)).toBeInTheDocument();
  });

  it('texto da API com HTML aparece escrito, não roda', () => {
    const r = normal(interacao);
    montar({ ...r, explicacao: '<img src=x onerror="alert(1)"> <script>alert(1)</script>' });
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(document.querySelector('img[src="x"]')).toBeNull();
  });

  it('fora do pnpm dev, o trace da API não aparece', () => {
    const r = normal({ ...interacao, trace: { etapas: [{ agente: 'seguranca_pre', duracao_ms: 1 }] } });
    vi.stubEnv('DEV', false);
    montar(r);
    expect(screen.queryByText('Modo demonstração: o que os agentes fizeram')).not.toBeInTheDocument();
  });

  it('no pnpm dev, com trace da API, mostra o modo demonstração', () => {
    vi.stubEnv('DEV', true);
    montar(normal({ ...interacao, trace: { etapas: [{ agente: 'seguranca_pre', duracao_ms: 1 }] } }));
    expect(screen.getByText('Modo demonstração: o que os agentes fizeram')).toBeInTheDocument();
  });

  it('sem trace, nada de modo demonstração, mesmo no dev', () => {
    montar(normal(interacao));
    expect(screen.queryByText('Modo demonstração: o que os agentes fizeram')).not.toBeInTheDocument();
  });

  it('nenhuma sugestão de "Perguntar mais" fala de dose', () => {
    montar(normal(interacao));
    const sugestoes = screen.getAllByRole('button').map((b) => b.textContent ?? '');
    expect(sugestoes.some((s) => /dose|dobrar|parar|trocar/i.test(s))).toBe(false);
  });
});
