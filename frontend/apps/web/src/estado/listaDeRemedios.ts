// A lista "Meus remédios": a leitura, que cada pergunta usa (medicamentos_em_uso). A escrita, da tela Meus
// remédios (consentimento e "Apagar tudo"), fica ao lado, em escritaDaLista.ts: separada só para não entrar
// no JavaScript inicial, que já está no limite de 150 KB, já que só a tela carregada sob demanda a usa.
// Com "Lembrar neste aparelho" ligado, a lista está no localStorage; senão, no sessionStorage.
export const CHAVE_DA_LISTA = 'bula-clara:remedios';

/** Lê a lista de uma área. Até pegar a área pode falhar (SecurityError com o armazenamento bloqueado).
 *  Lista vazia conta como "não tem": um `[]` esquecido no localStorage não pode esconder a lista da sessão. */
function lerDe(area: () => Storage): string[] | null {
  try {
    const bruto = area().getItem(CHAVE_DA_LISTA);
    if (bruto === null) return null;
    const lido: unknown = JSON.parse(bruto);
    if (!Array.isArray(lido)) return null;
    const nomes: string[] = [];
    const vistos = new Set<string>();
    for (const item of lido) {
      if (typeof item !== 'string') continue;
      const nome = item.trim();
      const chave = nome.toLocaleLowerCase('pt-BR');
      if (nome.length === 0 || nome.length > 80 || vistos.has(chave)) continue;
      vistos.add(chave);
      nomes.push(nome);
    }
    return nomes.length > 0 ? nomes : null;
  } catch {
    return null;
  }
}

/** Os nomes da lista, sem repetir, nos limites da API (até 20, de até 80 caracteres). */
export function lerListaDeRemedios(): string[] {
  return (lerDe(() => localStorage) ?? lerDe(() => sessionStorage) ?? []).slice(0, 20);
}

