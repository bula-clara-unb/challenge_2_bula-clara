import { readdirSync, readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { PESOS_USADOS, soPesosUsados } from './pesos-dos-icones.ts';

// Os arquivos de verdade do pacote: se uma versão nova do Phosphor mudar o formato, este teste quebra antes do build.
const pacote = dirname(dirname(createRequire(import.meta.url).resolve('@phosphor-icons/react')));
const defs = join(pacote, 'dist', 'defs');
const icones = readdirSync(defs).filter((a) => a.endsWith('.es.js'));
const OUTROS = ['thin', 'light', 'regular', 'bold', 'fill', 'duotone'].filter((p) => !PESOS_USADOS.includes(p));

function arquivosDoApp(pasta: string): string[] {
  return readdirSync(pasta, { withFileTypes: true }).flatMap((e) => {
    const caminho = join(pasta, e.name);
    if (e.isDirectory()) return arquivosDoApp(caminho);
    return /\.(tsx?|mdx)$/.test(e.name) ? [caminho] : [];
  });
}

describe('só os pesos usados dos ícones, no build (#58)', () => {
  it('acha os ícones do pacote', () => {
    expect(icones.length).toBeGreaterThan(1000);
  });

  it('em todo ícone, deixa só os pesos usados, iguais ao original, e o resto do arquivo inteiro', () => {
    for (const arquivo of icones) {
      const original = readFileSync(join(defs, arquivo), 'utf-8');
      const resultado = soPesosUsados(original, arquivo);
      for (const peso of OUTROS) expect(resultado, arquivo).not.toContain(`"${peso}",`);
      for (const peso of PESOS_USADOS) expect(resultado.match(new RegExp(`"${peso}",`, 'g')), arquivo).toHaveLength(1);
      const mapa = resultado.slice(resultado.indexOf('[\n'), resultado.lastIndexOf(']);'));
      expect(original, arquivo).toContain(mapa.trimEnd());
      expect(resultado.endsWith(original.slice(original.lastIndexOf(']);'))), arquivo).toBe(true);
      // Continua sendo JavaScript válido (sem o import e o export, que o Function não aceita).
      const corpo = resultado.replace(/^import .*$/m, '').replace(/export \{[\s\S]*\};?\s*$/, '');
      expect(() => new Function(corpo), arquivo).not.toThrow();
    }
  });

  it('para o build se o formato do arquivo mudar', () => {
    expect(() => soPesosUsados('export default 1;', 'x.es.js')).toThrow(/formato inesperado/);
  });

  it('o app e o design system só pedem pesos que o build mantém', () => {
    const raiz = join(import.meta.dirname, '..', '..', '..');
    const arquivos = [...arquivosDoApp(join(raiz, 'apps', 'web', 'src')), ...arquivosDoApp(join(raiz, 'packages', 'ui', 'src'))];
    expect(arquivos.length).toBeGreaterThan(50);
    for (const arquivo of arquivos) {
      const texto = readFileSync(arquivo, 'utf-8');
      expect(texto, `${arquivo}: o IconContext muda o peso padrão sem passar pelo weight`).not.toMatch(/IconContext/);
      for (const [, peso] of texto.matchAll(/weight[=:]\s*\{?\s*["']([a-z]+)["']/g)) {
        expect(PESOS_USADOS, `${arquivo} usa weight="${peso}"`).toContain(peso);
      }
    }
  });

  it('todo ícone desenhado passa o weight (sem ele, o Phosphor usa o regular, que o build tira)', () => {
    const raiz = join(import.meta.dirname, '..', '..', '..');
    const arquivos = [...arquivosDoApp(join(raiz, 'apps', 'web', 'src')), ...arquivosDoApp(join(raiz, 'packages', 'ui', 'src'))];
    let desenhados = 0;
    for (const arquivo of arquivos) {
      const texto = readFileSync(arquivo, 'utf-8');
      // Os ícones importados do Phosphor, mais as variáveis que recebem um ícone por prop (Icone, IconeConfirmar).
      const nomes = new Set(['Icone', 'IconeConfirmar']);
      for (const [, lista] of texto.matchAll(/import\s*\{([^}]*)\}\s*from '@phosphor-icons\/react'/g)) {
        for (const parte of (lista ?? '').split(',')) {
          const nome = parte.trim().split(/\s+as\s+/).pop()?.trim();
          if (nome && !nome.startsWith('type ')) nomes.add(nome);
        }
      }
      for (const nome of nomes) {
        for (const [tag] of texto.matchAll(new RegExp(`<${nome}\\b[^>]*>`, 'g'))) {
          desenhados += 1;
          expect(tag, `${arquivo}: ícone sem weight`).toMatch(/\bweight=/);
        }
      }
    }
    expect(desenhados).toBeGreaterThan(10);
  });
});
