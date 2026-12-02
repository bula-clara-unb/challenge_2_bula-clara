import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import { esquecerTudo, lerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';

describe('Perguntar', () => {
  beforeEach(() => {
    esquecerTudo();
    simularApi({ '/saude': saude, '/perguntar': interacao });
  });

  it('mostra o título, a explicação e os três exemplos do canvas, na ordem', () => {
    renderizar('/');
    expect(screen.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeInTheDocument();
    const exemplos = screen.getAllByRole('button', { name: /\?$/ }).map((botao) => botao.textContent);
    expect(exemplos).toEqual([
      'Posso tomar ibuprofeno com losartana?',
      'Para que serve a losartana?',
      'Posso dobrar a dose da losartana?',
    ]);
  });

  it('com câmera e microfone na caixa de pergunta (#49)', () => {
    renderizar('/');
    expect(screen.getByRole('button', { name: 'Fotografar a caixa' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Perguntar falando' })).toBeInTheDocument();
  });

  it('o exemplo vai para a API como qualquer pergunta e abre a resposta', async () => {
    const { roteador } = renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }));
    expect(roteador.state.location.pathname).toBe('/resposta');
    const { id } = roteador.state.location.state as { id: string };
    expect(lerPergunta(id)?.pergunta).toBe('Posso dobrar a dose da losartana?');
  });

  it('a pergunta digitada também', async () => {
    const { roteador } = renderizar('/');
    await userEvent.type(screen.getByRole('textbox', { name: 'Sua pergunta' }), 'Para que serve a losartana?{Enter}');
    expect(roteador.state.location.pathname).toBe('/resposta');
  });

  it('nenhum nome de remédio vai para a URL', async () => {
    const { roteador } = renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }));
    expect(roteador.state.location.pathname + roteador.state.location.search).toBe('/resposta');
  });
});
