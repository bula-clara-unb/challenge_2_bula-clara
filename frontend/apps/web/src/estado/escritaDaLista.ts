// A escrita da lista "Meus remédios" (#47). Fica em estado/, e não na tela, como a leitura ao lado
// (listaDeRemedios.ts). Separada da leitura só por causa do orçamento de JavaScript inicial: quem escreve é
// só a tela Meus remédios, que carrega sob demanda.
import { CHAVE_DA_LISTA, lerListaDeRemedios } from './listaDeRemedios';

// Com "Lembrar neste aparelho" desligado (o padrão), a lista vive só no sessionStorage. Ligado, ela passa
// para o localStorage, junto com a marca do consentimento. Desligar apaga o localStorage na hora.
export const CHAVE_DO_CONSENTIMENTO = 'bula-clara:lembrar-remedios';
export const LIMITE_DE_REMEDIOS = 20;
export const LIMITE_DO_NOME = 80;

/** Grava a lista e diz se deu certo. Quem chama só apaga a outra cópia quando esta foi gravada. */
function escrever(area: () => Storage, nomes: string[]): boolean {
  try {
    if (nomes.length === 0) area().removeItem(CHAVE_DA_LISTA);
    else area().setItem(CHAVE_DA_LISTA, JSON.stringify(nomes));
    return true;
  } catch {
    // Armazenamento bloqueado ou cheio: a lista vale só enquanto a tela estiver aberta.
    return false;
  }
}

function apagar(area: () => Storage, chave: string) {
  try {
    area().removeItem(chave);
  } catch {
    // Sem acesso ao armazenamento, não há o que apagar.
  }
}

/** Tira espaços, repetições e o que passa dos limites da API (até 20 nomes, de até 80 caracteres). */
export function limparLista(nomes: readonly string[]): string[] {
  const vistos = new Set<string>();
  const limpos: string[] = [];
  for (const bruto of nomes) {
    // Espaços repetidos no meio contam como um só: "Acido  acetilsalicilico" é o mesmo remédio.
    const nome = bruto.trim().replace(/\s+/g, ' ');
    const chave = nome.toLocaleLowerCase('pt-BR');
    if (nome.length === 0 || nome.length > LIMITE_DO_NOME || vistos.has(chave)) continue;
    vistos.add(chave);
    limpos.push(nome);
    if (limpos.length === LIMITE_DE_REMEDIOS) break;
  }
  return limpos;
}

/** O consentimento "Lembrar neste aparelho". Começa desligado. */
export function lembrarNesteAparelho(): boolean {
  try {
    return localStorage.getItem(CHAVE_DO_CONSENTIMENTO) === 'sim';
  } catch {
    return false;
  }
}

/** Guarda a lista onde o consentimento manda e devolve a lista que ficou (já limpa). */
export function salvarListaDeRemedios(nomes: readonly string[]): string[] {
  const lista = limparLista(nomes);
  if (lembrarNesteAparelho()) {
    // Se o localStorage não aceitar (cheio, por exemplo), a cópia da sessão fica: a lista nunca some
    // sem a pessoa pedir, porque sem ela as interações com os remédios de uso não são checadas.
    if (escrever(() => localStorage, lista)) apagar(() => sessionStorage, CHAVE_DA_LISTA);
    else escrever(() => sessionStorage, lista);
  } else {
    escrever(() => sessionStorage, lista);
  }
  return lista;
}

/** Liga: a lista passa para o localStorage. Desliga: o localStorage é apagado na hora, e a lista volta
 *  para o sessionStorage, para a pessoa não perder o que digitou nesta visita. */
export function mudarLembrarNesteAparelho(ligado: boolean) {
  const atual = lerListaDeRemedios();
  if (ligado) {
    try {
      localStorage.setItem(CHAVE_DO_CONSENTIMENTO, 'sim');
    } catch {
      // Sem localStorage, o consentimento não tem onde ficar: a lista continua só na sessão.
      return;
    }
    if (escrever(() => localStorage, atual)) {
      apagar(() => sessionStorage, CHAVE_DA_LISTA);
    } else {
      // A lista não coube no localStorage: o consentimento volta atrás e a lista continua na sessão.
      apagar(() => localStorage, CHAVE_DO_CONSENTIMENTO);
    }
  } else {
    apagar(() => localStorage, CHAVE_DA_LISTA);
    apagar(() => localStorage, CHAVE_DO_CONSENTIMENTO);
    escrever(() => sessionStorage, atual);
  }
}

/** "Apagar tudo": a lista sai dos dois armazenamentos. O consentimento fica como a pessoa deixou. */
export function apagarListaDeRemedios() {
  apagar(() => localStorage, CHAVE_DA_LISTA);
  apagar(() => sessionStorage, CHAVE_DA_LISTA);
}
