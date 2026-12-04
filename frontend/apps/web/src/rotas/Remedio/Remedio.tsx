import {
  Accordion,
  DisclaimerFooter,
  Disclosure,
  Heading,
  ListenButton,
  ProvenanceSeal,
  SECOES_DA_BULA,
  Text,
} from '@bula-clara/ui';
import { useQuery } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { buscarFicha, ErroDoCliente, useSaude, type Ficha } from '../../dados';
import { lerFonte } from '../../estado/fontes';
import { useFocoAoAbrirSobDemanda } from '../../moldura/focoSobDemanda';
import { Moldura } from '../../moldura/Moldura';
import { ErroDaPergunta } from '../Resposta/ErroDaPergunta';

function idDoEstado(estado: unknown): string | undefined {
  const id = (estado as { id?: unknown } | null)?.id;
  return typeof id === 'string' ? id : undefined;
}

/**
 * O id da ficha na API a partir do nome do trecho: "Losartana" vira "losartana", e "Ácido acetilsalicílico",
 * "acido_acetilsalicilico" (o mesmo que o GET /medicamentos devolve: minúsculas, sem acento, "_" no espaço).
 */
export function idDoRemedio(nome: string): string {
  return nome
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim()
    .replace(/\s+/g, '_')
    .replace(/[^a-z0-9_+]/g, '');
}

/** O título da seção: a pergunta da página Padrões/Ficha do remédio ("4. O que devo saber antes de usar?"). */
function tituloDaSecao(numero: number, daApi: string) {
  const secao = SECOES_DA_BULA.find((s) => s.numero === numero);
  return secao ? `${secao.numero}. ${secao.pergunta}` : daApi;
}

function normalizar(texto: string) {
  return texto.replace(/\s+/g, ' ').trim().toLocaleLowerCase('pt-BR');
}

/**
 * Acha a frase citada no texto da seção, sem diferença de maiúscula nem de espaços. Devolve o trecho como
 * está na bula e o restante do texto. Se a frase não está na bula (a LLM pode ter dito com outras palavras),
 * não há destaque: a ficha nunca mostra como "da bula" algo que não está nela.
 */
export function separarCitacao(texto: string, frase: string): { citado: string; restante: string } | null {
  const alvo = normalizar(frase).replace(/[.!?]$/, '');
  if (alvo.length === 0) return null;
  // Mapeia cada posição do texto normalizado para a do original, para devolver o trecho exato da bula.
  const posicoes: number[] = [];
  let normalizado = '';
  for (let i = 0; i < texto.length; i += 1) {
    const ehEspaco = /\s/.test(texto[i] ?? '');
    if (ehEspaco && (normalizado.length === 0 || normalizado.endsWith(' '))) continue;
    normalizado += ehEspaco ? ' ' : (texto[i] ?? '').toLocaleLowerCase('pt-BR');
    posicoes.push(i);
  }
  const inicio = normalizado.indexOf(alvo);
  if (inicio < 0) return null;
  const de = posicoes[inicio] ?? 0;
  let ate = (posicoes[inicio + alvo.length - 1] ?? de) + 1;
  // Leva junto a pontuação final da frase, se a bula tiver.
  if (/[.!?]/.test(texto[ate] ?? '')) ate += 1;
  const restante = `${texto.slice(0, de)} ${texto.slice(ate)}`.replace(/\s+/g, ' ').trim();
  return { citado: texto.slice(de, ate).trim(), restante };
}

function textoParaOuvir(ficha: Ficha) {
  const secoes = ficha.secoes.map((secao) => `${tituloDaSecao(secao.numero, secao.pergunta)} ${secao.texto}`);
  return [`${ficha.medicamento}.`, ...secoes].join(' ');
}

function SecaoCitada({ texto, frase }: { texto: string; frase: string }) {
  const citacao = separarCitacao(texto, frase);
  if (!citacao) return <p>{texto}</p>;
  return (
    <div className="flex flex-col gap-2">
      <Text variante="rotulo" elemento="p">
        Citado na sua resposta
      </Text>
      <p>
        <mark className="bg-caution-bg text-caution-text">“{citacao.citado}”</mark>
      </p>
      {citacao.restante ? <p>{citacao.restante}</p> : null}
    </div>
  );
}

/**
 * Ficha do remédio (#46), carregada sob demanda. Chega pelo SourceChip da Resposta, com só o id da fonte no
 * estado do router; o remédio, a seção e a frase ficam na memória da página (estado/fontes.ts). Recarregou
 * (o id não existe mais) ou chegou sem id: volta para o início, sem mensagem. Abre a seção citada e destaca a
 * frase. Todo texto da bula vem da API e entra como texto do React (regra 8).
 */
export default function Remedio() {
  const navigate = useNavigate();
  const location = useLocation();
  const fonte = lerFonte(idDoEstado(location.state));
  const id = fonte ? idDoRemedio(fonte.medicamento) : undefined;
  const ficha = useQuery({
    queryKey: ['ficha', id],
    queryFn: ({ signal }) => buscarFicha(id ?? '', signal),
    enabled: id !== undefined,
    // A ficha não muda durante a visita; voltar e tocar outro chip do mesmo remédio não pede de novo.
    staleTime: Infinity,
  });
  const { data: saude } = useSaude();
  useFocoAoAbrirSobDemanda();

  useEffect(() => {
    if (!fonte) navigate('/', { replace: true });
  }, [fonte, navigate]);

  if (!fonte) return null;

  return (
    <Moldura titulo="Ficha do remédio" topo="voltar" onVoltar={() => navigate(-1)}>
      <div className="flex max-w-medida flex-col gap-4">
        {/* O nome já é conhecido pelo chip: o h1 existe desde o primeiro quadro e recebe o foco (regra 6). */}
        <Heading nivel={1}>{ficha.data?.medicamento ?? fonte.medicamento}</Heading>
        {ficha.isError ? (
          <ErroDaPergunta
            erro={ficha.error instanceof ErroDoCliente ? ficha.error.tipo : 'formato'}
            onTentarDeNovo={() => void ficha.refetch()}
          />
        ) : null}
        {ficha.data ? (
          <>
            <ProvenanceSeal bulas={[{ versao: ficha.data.versao }]} />
            <ListenButton texto={textoParaOuvir(ficha.data)} rotulo="Ouvir esta página" />
            <Text variante="rotulo" elemento="p">
              Nesta bula
            </Text>
            <Accordion defaultExpandedKeys={[String(fonte.secao)]}>
              {ficha.data.secoes.map((secao) => (
                <Disclosure
                  key={secao.numero}
                  id={String(secao.numero)}
                  titulo={tituloDaSecao(secao.numero, secao.pergunta)}
                  nivelTitulo={2}
                >
                  {secao.numero === fonte.secao ? <SecaoCitada texto={secao.texto} frase={fonte.frase} /> : <p>{secao.texto}</p>}
                </Disclosure>
              ))}
            </Accordion>
            {saude ? <DisclaimerFooter>{saude.aviso_legal}</DisclaimerFooter> : null}
          </>
        ) : null}
      </div>
    </Moldura>
  );
}
