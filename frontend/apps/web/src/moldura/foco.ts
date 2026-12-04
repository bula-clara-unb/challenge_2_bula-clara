/** Leva o foco ao título principal (h1) da tela. Sem h1 (resposta ainda carregando), vai ao <main>. */
export function focarTituloPrincipal() {
  const alvo = document.querySelector<HTMLElement>('#conteudo h1') ?? document.getElementById('conteudo');
  if (!alvo) return;
  if (!alvo.hasAttribute('tabindex')) alvo.setAttribute('tabindex', '-1');
  alvo.focus();
}

// Já houve navegação dentro do app nesta carga da página? Fica só na memória: recarregar zera, e a
// primeira tela da visita volta a ser do navegador. O history.state não serve, porque sobrevive ao F5.
let navegouNoApp = false;

/** Chamado pela raiz do app a cada troca de tela. */
export function marcarNavegacaoNoApp() {
  navegouNoApp = true;
}

export function houveNavegacaoNoApp() {
  return navegouNoApp;
}
