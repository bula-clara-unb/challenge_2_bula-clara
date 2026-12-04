// No máximo 150 KB de JavaScript inicial (gzip): o que o index.html carrega antes da primeira tela.
// Chegou a subir para 155 KB com Meus remédios e Sobre; voltou para 150 com o React Router de produção e só o
// peso bold dos ícones no build (#58, vite.config.ts).
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

// Aqui KB quer dizer 1024 bytes (KiB), não 1000.
const LIMITE = 150 * 1024;
const dist = new URL('../dist/', import.meta.url);
const html = readFileSync(new URL('index.html', dist), 'utf-8');
const arquivos = [...html.matchAll(/(?:src|href)="\/(assets\/[^"]+\.js)"/g)].map((m) => m[1]);
if (arquivos.length === 0) {
  console.error('Nenhum JavaScript no dist/index.html. Rode o build antes.');
  process.exit(1);
}
const total = arquivos.reduce((soma, arquivo) => soma + gzipSync(readFileSync(new URL(arquivo, dist))).length, 0);
console.log(`JavaScript inicial: ${(total / 1024).toFixed(1)} KB gzip (limite: ${LIMITE / 1024} KB)`);
if (total > LIMITE) process.exit(1);
