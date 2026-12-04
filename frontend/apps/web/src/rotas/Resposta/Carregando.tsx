import { useEffect, useState } from 'react';

// As etapas da página Textos da interface. Mudam com o tempo; a resposta pode levar mais de 10 segundos.
const ETAPAS = ['Identificando os remédios…', 'Lendo a bula…', 'Checando interações…', 'Conferindo a segurança…'];
const INTERVALO_MS = 2500;

/**
 * A etapa atual enquanto `carregando`; vazio quando não há nada carregando. `chave` é o id da pergunta:
 * cada pergunta nova começa da primeira etapa, sem setState dentro do efeito (regra do react-hooks 7).
 */
export function useEtapaDoCarregamento(carregando: boolean, chave: string | undefined): string {
  const [contagem, setContagem] = useState({ chave, etapa: 0 });
  useEffect(() => {
    if (!carregando) return;
    const relogio = setInterval(
      () =>
        setContagem((atual) => ({
          chave,
          etapa: atual.chave === chave ? Math.min(atual.etapa + 1, ETAPAS.length - 1) : 1,
        })),
      INTERVALO_MS,
    );
    return () => clearInterval(relogio);
  }, [carregando, chave]);
  const etapa = contagem.chave === chave ? contagem.etapa : 0;
  return carregando ? (ETAPAS[etapa] ?? '') : '';
}
