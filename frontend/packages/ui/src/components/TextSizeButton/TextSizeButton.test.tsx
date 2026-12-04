import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { proximaEscala, TextSizeButton } from './TextSizeButton';

describe('TextSizeButton', () => {
  it('alterna 100, 120, 140 e volta a 100', () => {
    expect(proximaEscala(100)).toBe(120);
    expect(proximaEscala(120)).toBe(140);
    expect(proximaEscala(140)).toBe(100);
  });

  it('o nome diz o tamanho atual', () => {
    render(<TextSizeButton escala={120} onMudar={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'Aumentar o texto, agora em 120%' })).toBeInTheDocument();
  });

  it('em 140%, o nome diz que volta ao normal', () => {
    render(<TextSizeButton escala={140} onMudar={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'Voltar o texto ao tamanho normal' })).toBeInTheDocument();
  });

  it('o toque manda o próximo tamanho', async () => {
    const onMudar = vi.fn();
    render(<TextSizeButton escala={100} onMudar={onMudar} />);
    await userEvent.click(screen.getByRole('button'));
    expect(onMudar).toHaveBeenCalledWith(120);
  });

  it('com o texto aumentado, fica preenchido, como no canvas', () => {
    const { rerender } = render(<TextSizeButton escala={100} onMudar={vi.fn()} />);
    expect(screen.getByRole('button')).not.toHaveAttribute('data-aumentado');
    rerender(<TextSizeButton escala={120} onMudar={vi.fn()} />);
    expect(screen.getByRole('button')).toHaveAttribute('data-aumentado');
  });

  it('nunca chama o botão de "A mais"', () => {
    render(<TextSizeButton escala={100} onMudar={vi.fn()} />);
    expect(screen.getByRole('button')).not.toHaveAccessibleName(/A mais/);
  });
});
