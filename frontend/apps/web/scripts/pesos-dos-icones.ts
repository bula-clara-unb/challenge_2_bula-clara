import type { Plugin } from 'vite';

// Cada ícone do Phosphor traz os seis pesos (thin, light, regular, bold, fill, duotone) num Map, e o app só
// desenha o bold: os componentes do @bula-clara/ui sempre passam weight="bold". No build, este plugin deixa só
// os pesos de PESOS_USADOS em cada ícone, o que tira alguns KB do JavaScript inicial (#58). No dev, no Storybook
// e nos testes, o pacote fica como está. Para usar outro peso, acrescente-o aqui: o teste deste arquivo recusa
// um weight fora da lista, porque no build o ícone sairia vazio.
export const PESOS_USADOS = ['bold'];
const ARQUIVO_DO_ICONE = /@phosphor-icons[\\/]react[\\/]dist[\\/]defs[\\/][^\\/]+\.es\.js$/;
const ENTRADA = /\[\s*"(thin|light|regular|bold|fill|duotone)",/g;

export function soPesosUsados(codigo: string, arquivo: string): string {
  const entradas = [...codigo.matchAll(ENTRADA)];
  const primeira = entradas[0]?.index;
  const fim = codigo.lastIndexOf(']);');
  if (primeira === undefined || fim === -1) {
    // Se o formato do pacote mudar, o build para aqui em vez de sair com ícones vazios.
    throw new Error(`pesos-dos-icones: formato inesperado em ${arquivo}`);
  }
  const mantidas = entradas.flatMap((entrada, i) => {
    if (!PESOS_USADOS.includes(entrada[1] ?? '')) return [];
    const proxima = entradas[i + 1]?.index ?? fim;
    return [codigo.slice(entrada.index, proxima).trimEnd().replace(/,$/, '')];
  });
  if (mantidas.length !== PESOS_USADOS.length) {
    throw new Error(`pesos-dos-icones: ${arquivo} não tem todos os pesos de ${PESOS_USADOS.join(', ')}`);
  }
  return `${codigo.slice(0, primeira)}${mantidas.join(',\n  ')}\n${codigo.slice(fim)}`;
}

export function pluginSoPesosUsados(): Plugin {
  return {
    name: 'bula-clara:pesos-dos-icones',
    apply: 'build',
    transform(codigo, id) {
      if (!ARQUIVO_DO_ICONE.test(id)) return null;
      return { code: soPesosUsados(codigo, id), map: null };
    },
  };
}
