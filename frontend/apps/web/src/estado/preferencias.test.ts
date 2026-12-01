import { beforeEach, describe, expect, it } from 'vitest';
import { iniciarPreferencias, lerPreferencias, mudarContraste, mudarEscala } from './preferencias';

describe('preferências', () => {
  beforeEach(() => {
    localStorage.clear();
    delete document.documentElement.dataset.escala;
    delete document.documentElement.dataset.contraste;
    iniciarPreferencias();
  });

  it('sem nada salvo: 100% e o contraste do sistema', () => {
    iniciarPreferencias();
    expect(lerPreferencias()).toEqual({ escala: 100, contraste: null });
    expect(document.documentElement.dataset.escala).toBe('100');
    expect(document.documentElement.dataset.contraste).toBeUndefined();
  });

  it('a escala fica salva e vai para o <html>', () => {
    mudarEscala(140);
    expect(localStorage.getItem('bula-clara:escala')).toBe('140');
    expect(document.documentElement.dataset.escala).toBe('140');
    iniciarPreferencias();
    expect(lerPreferencias().escala).toBe(140);
  });

  it('o contraste fica salvo e vai para o <html>', () => {
    mudarContraste('alto');
    expect(document.documentElement.dataset.contraste).toBe('alto');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('alto');
  });

  it('valor estranho no localStorage volta ao padrão', () => {
    localStorage.setItem('bula-clara:escala', '999');
    localStorage.setItem('bula-clara:contraste', 'roxo');
    iniciarPreferencias();
    expect(lerPreferencias()).toEqual({ escala: 100, contraste: null });
  });
});
