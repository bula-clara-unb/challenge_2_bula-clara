import { useEffect } from 'react';
import { focarTituloPrincipal, houveNavegacaoNoApp } from './foco';

/**
 * Para as telas carregadas sob demanda: quando a navegação termina, a tela ainda está baixando e o
 * foco no título (regra 6) não tem onde cair. A tela chama este hook e leva o foco ao aparecer.
 * Na primeira tela da visita, inclusive depois de recarregar, o navegador decide, como no resto do app.
 */
export function useFocoAoAbrirSobDemanda() {
  useEffect(() => {
    if (houveNavegacaoNoApp()) focarTituloPrincipal();
  }, []);
}
