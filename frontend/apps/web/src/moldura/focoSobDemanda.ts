import { useEffect } from 'react';
import { focarTituloPrincipal } from './foco';

/**
 * Para as telas carregadas sob demanda: quando a navegação termina, a tela ainda está baixando e o
 * foco no título (regra 6) não tem onde cair. A tela chama este hook e leva o foco ao aparecer.
 * Na primeira tela da visita (sem `key` no history.state do React Router), o navegador decide, como no
 * resto do app. Fica fora do foco.ts e não usa o useLocation de propósito: só as telas sob demanda usam,
 * e o JavaScript inicial está no limite de 150 KB.
 */
export function useFocoAoAbrirSobDemanda() {
  useEffect(() => {
    const estado = window.history.state as { key?: string } | null;
    if (estado?.key && estado.key !== 'default') focarTituloPrincipal();
  }, []);
}
