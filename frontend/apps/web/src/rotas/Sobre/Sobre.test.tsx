import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import saude from '../../../e2e/cenarios/saude.json';
import { iniciarPreferencias } from '../../estado/preferencias';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';
import { TEXTOS_DO_SOBRE } from './Sobre';

describe('Sobre', () => {
  beforeEach(() => {
    simularApi({ '/saude': saude });
    iniciarPreferencias();
  });

  it('mostra o que é, o que não faz, de onde vêm as bulas e a privacidade', async () => {
    renderizar('/sobre');
    expect(await screen.findByRole('heading', { level: 1, name: 'Sobre' })).toBeInTheDocument();
    for (const titulo of ['O que é o Bula Clara', 'O que ele não faz', 'De onde vêm as bulas', 'Privacidade']) {
      expect(screen.getByRole('heading', { level: 2, name: titulo })).toBeInTheDocument();
    }
    expect(screen.getByText(TEXTOS_DO_SOBRE.oQueNaoFaz)).toBeInTheDocument();
    expect(screen.getByText(TEXTOS_DO_SOBRE.privacidade2)).toBeInTheDocument();
  });

  it('o aviso legal é o que veio do /saude', async () => {
    renderizar('/sobre');
    expect(await screen.findByText(saude.aviso_legal)).toBeInTheDocument();
  });

  it('o interruptor muda o data-contraste do <html> e fica salvo', async () => {
    renderizar('/sobre');
    const interruptor = await screen.findByRole('switch', { name: 'Alto contraste' });
    expect(interruptor).not.toBeChecked();
    await userEvent.click(interruptor);
    expect(interruptor).toBeChecked();
    expect(document.documentElement.dataset.contraste).toBe('alto');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('alto');
    await userEvent.click(interruptor);
    expect(document.documentElement.dataset.contraste).toBe('padrao');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('padrao');
  });

  it('com a escolha salva, o interruptor já abre ligado', async () => {
    localStorage.setItem('bula-clara:contraste', 'alto');
    iniciarPreferencias();
    renderizar('/sobre');
    expect(await screen.findByRole('switch', { name: 'Alto contraste' })).toBeChecked();
  });
});
