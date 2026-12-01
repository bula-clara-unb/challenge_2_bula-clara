// A+ e contraste: preferência de leitura, não dado de saúde, então ficam no localStorage sem pedir
// consentimento (docs/app-web.md). Vão para o <html> como data-escala e data-contraste.
import type { EscalaDoTexto } from '@bula-clara/ui';
import { useSyncExternalStore } from 'react';

export type Contraste = 'padrao' | 'alto';

export interface Preferencias {
  escala: EscalaDoTexto;
  /** null: segue o prefers-contrast do sistema. */
  contraste: Contraste | null;
}

const CHAVE_ESCALA = 'bula-clara:escala';
const CHAVE_CONTRASTE = 'bula-clara:contraste';

function ler(chave: string): string | null {
  try {
    return localStorage.getItem(chave);
  } catch {
    return null;
  }
}

function salvar(chave: string, valor: string) {
  try {
    localStorage.setItem(chave, valor);
  } catch {
    // Navegador sem armazenamento: a preferência vale só até fechar a página.
  }
}

function lerDoArmazenamento(): Preferencias {
  const escala = Number(ler(CHAVE_ESCALA));
  const contraste = ler(CHAVE_CONTRASTE);
  return {
    escala: escala === 120 || escala === 140 ? escala : 100,
    contraste: contraste === 'alto' || contraste === 'padrao' ? contraste : null,
  };
}

let atuais: Preferencias = { escala: 100, contraste: null };
const ouvintes = new Set<() => void>();

function aplicar() {
  const html = document.documentElement;
  html.dataset.escala = String(atuais.escala);
  if (atuais.contraste) html.dataset.contraste = atuais.contraste;
  else delete html.dataset.contraste;
  ouvintes.forEach((ouvinte) => ouvinte());
}

/** Chamado no main.tsx, antes de montar o app, para a primeira tela já sair no tamanho certo. */
export function iniciarPreferencias() {
  atuais = lerDoArmazenamento();
  aplicar();
}

export function lerPreferencias(): Preferencias {
  return atuais;
}

export function mudarEscala(escala: EscalaDoTexto) {
  atuais = { ...atuais, escala };
  salvar(CHAVE_ESCALA, String(escala));
  aplicar();
}

export function mudarContraste(contraste: Contraste) {
  atuais = { ...atuais, contraste };
  salvar(CHAVE_CONTRASTE, contraste);
  aplicar();
}

function assinar(ouvinte: () => void) {
  ouvintes.add(ouvinte);
  return () => ouvintes.delete(ouvinte);
}

export function usePreferencias(): Preferencias {
  return useSyncExternalStore(assinar, lerPreferencias);
}
