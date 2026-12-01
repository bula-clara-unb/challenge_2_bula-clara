// A lista "Meus remédios". A tela que edita a lista (com o consentimento e o "Apagar tudo") é da issue
// de Meus remédios. Aqui fica só a leitura que cada pergunta usa (medicamentos_em_uso).
// Com "Lembrar neste aparelho" ligado, a lista está no localStorage; senão, no sessionStorage.
export const CHAVE_DA_LISTA = 'bula-clara:remedios';

function lerDe(area: Storage): string[] | null {
  try {
    const bruto = area.getItem(CHAVE_DA_LISTA);
    if (bruto === null) return null;
    const lido: unknown = JSON.parse(bruto);
    if (!Array.isArray(lido)) return null;
    return lido.filter((nome): nome is string => typeof nome === 'string' && nome.length > 0 && nome.length <= 80);
  } catch {
    return null;
  }
}

/** Os nomes da lista, nos limites da API (até 20, de até 80 caracteres). */
export function lerListaDeRemedios(): string[] {
  return (lerDe(localStorage) ?? lerDe(sessionStorage) ?? []).slice(0, 20);
}
