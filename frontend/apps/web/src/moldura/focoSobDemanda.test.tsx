import { render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

// O marcador de navegação vive no módulo: cada teste importa uma cópia nova, como uma página recarregada.
async function carregar() {
  vi.resetModules();
  const foco = await import('./foco');
  const { useFocoAoAbrirSobDemanda } = await import('./focoSobDemanda');
  function TelaSobDemanda() {
    useFocoAoAbrirSobDemanda();
    return (
      <main id="conteudo">
        <h1>Sobre</h1>
      </main>
    );
  }
  return { foco, TelaSobDemanda };
}

describe('foco nas telas sob demanda', () => {
  beforeEach(() => {
    // Mesmo com o history.state de uma navegação anterior (o que sobra depois do F5), quem manda é a memória.
    window.history.replaceState({ key: 'abc123', idx: 1 }, '');
  });

  it('na primeira tela da visita (ou depois de recarregar), o navegador decide', async () => {
    const { TelaSobDemanda } = await carregar();
    render(<TelaSobDemanda />);
    expect(screen.getByRole('heading', { level: 1 })).not.toHaveFocus();
  });

  it('chegando por navegação dentro do app, o foco vai para o título', async () => {
    const { foco, TelaSobDemanda } = await carregar();
    foco.marcarNavegacaoNoApp();
    render(<TelaSobDemanda />);
    expect(screen.getByRole('heading', { level: 1 })).toHaveFocus();
  });
});
