/** Leva o foco ao título principal (h1) da tela. Sem h1 (resposta ainda carregando), vai ao <main>. */
export function focarTituloPrincipal() {
  const alvo = document.querySelector<HTMLElement>('#conteudo h1') ?? document.getElementById('conteudo');
  if (!alvo) return;
  if (!alvo.hasAttribute('tabindex')) alvo.setAttribute('tabindex', '-1');
  alvo.focus();
}
