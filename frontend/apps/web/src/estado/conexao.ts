// Estado da conexão para mostrar a tela sem conexão quando o aparelho fica offline.
// Não sai sozinho no evento `online`: a pessoa aciona "Tentar de novo" para confirmar a volta.
import { useSyncExternalStore } from 'react';

function navegadorSemConexao(): boolean {
  return typeof navigator !== 'undefined' && navigator.onLine === false;
}

let semConexao = navegadorSemConexao();
const ouvintes = new Set<() => void>();

function avisar() {
  ouvintes.forEach((ouvinte) => ouvinte());
}

function aoFicarOffline() {
  if (semConexao) return;
  semConexao = true;
  avisar();
}

function assinar(ouvinte: () => void) {
  if (ouvintes.size === 0 && typeof window !== 'undefined') {
    window.addEventListener('offline', aoFicarOffline);
  }
  ouvintes.add(ouvinte);
  return () => {
    ouvintes.delete(ouvinte);
    if (ouvintes.size === 0 && typeof window !== 'undefined') {
      window.removeEventListener('offline', aoFicarOffline);
    }
  };
}

/** Volta a mostrar o app se o navegador já estiver online; continua sem conexão se ainda estiver offline. */
export function tentarReconectar(): boolean {
  if (navegadorSemConexao()) {
    if (!semConexao) {
      semConexao = true;
      avisar();
    }
    return false;
  }
  if (semConexao) {
    semConexao = false;
    avisar();
  }
  return true;
}

export function useSemConexao(): boolean {
  return useSyncExternalStore(assinar, () => semConexao, () => false);
}

/** Só para os testes: relê o `navigator.onLine`. */
export function reiniciarConexao() {
  semConexao = navegadorSemConexao();
  avisar();
}
