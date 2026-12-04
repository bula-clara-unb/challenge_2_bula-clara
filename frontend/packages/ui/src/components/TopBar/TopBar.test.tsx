import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { TopBar } from './TopBar';

describe('TopBar', () => {
  it('é o cabeçalho da página, com o nome levando ao início', () => {
    render(<TopBar />);
    expect(screen.getByRole('banner')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Bula Clara' })).toHaveAttribute('href', '/');
  });

  it('com onVoltar, mostra "Voltar" no lugar do nome', async () => {
    const onVoltar = vi.fn();
    render(<TopBar onVoltar={onVoltar} />);
    expect(screen.queryByRole('link', { name: 'Bula Clara' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Voltar' }));
    expect(onVoltar).toHaveBeenCalledOnce();
  });
});
