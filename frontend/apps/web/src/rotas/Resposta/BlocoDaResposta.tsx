import {
  Alert,
  AnswerHeadline,
  DemoTrace,
  DisclaimerFooter,
  InteractionCallout,
  ListenButton,
  Prose,
  ProvenanceSeal,
  ReasoningSteps,
  SourceChip,
  SuggestionChip,
  sugestoesDePerguntarMais,
  Text,
} from '@bula-clara/ui';
import type { RespostaNormal } from '../../dados';
import type { FonteCitada } from '../../estado/fontes';
import { fraseDaCitacao } from './citacoes';

export interface BlocoDaRespostaProps {
  pergunta: string;
  resposta: RespostaNormal;
  onPerguntar: (pergunta: string) => void;
  /** Toque num SourceChip: abre a Ficha na seção citada, com a frase que a citação acompanha. */
  onAbrirFonte: (fonte: FonteCitada) => void;
}

function semCitacoes(texto: string) {
  return texto.replace(/\s*\[\d+\]/g, '');
}

/** O que o Ouvir lê: a frase-resposta, os avisos do backend e a explicação, sem as citações [n]. */
export function textoParaOuvir(resposta: RespostaNormal) {
  return semCitacoes([resposta.frase_resposta, ...resposta.avisos, resposta.explicacao].filter(Boolean).join(' '));
}

/**
 * A resposta normal, nas camadas da página Padrões/Bloco de resposta. Todo texto vem da API e entra
 * como texto do React (regra 8). Cada trecho citado vira um SourceChip, que abre a Ficha na seção citada.
 */
export function BlocoDaResposta({ pergunta, resposta, onPerguntar, onAbrirFonte }: BlocoDaRespostaProps) {
  const principal = resposta.medicamentos[0];
  const sugestoes = principal
    ? sugestoesDePerguntarMais({ remedio: { nome: principal }, outros: resposta.considerados_da_lista, pergunta })
    : [];
  // O funcionamento interno só aparece no pnpm dev, mesmo que a API mande o trace por engano.
  const trace = import.meta.env.DEV ? resposta.trace : undefined;

  return (
    // <article>: cada resposta é um bloco completo (ver o comentário na página Padrões).
    <article className="flex max-w-medida flex-col gap-6">
      <AnswerHeadline pergunta={pergunta} consideradosTambem={resposta.considerados_da_lista} nivel={1}>
        {resposta.frase_resposta}
      </AnswerHeadline>
      {resposta.avisos.map((aviso, i) => (
        <Alert key={`${i}-${aviso}`} tom="cuidado" nivelTitulo={2} titulo={aviso} />
      ))}
      <ListenButton texto={textoParaOuvir(resposta)} />
      {resposta.interacoes.length > 0 ? (
        <div className="flex flex-col gap-3">
          {resposta.interacoes.map((interacao, i) =>
            interacao.secao === null ? (
              <InteractionCallout key={`${i}-${interacao.remedios.join('+')}`} remedios={interacao.remedios} secao={null} nivelTitulo={2} />
            ) : (
              <InteractionCallout
                key={`${i}-${interacao.remedios.join('+')}`}
                remedios={interacao.remedios}
                secao={interacao.secao}
                evidencia={interacao.evidencia}
                nivelTitulo={2}
              />
            ),
          )}
        </div>
      ) : null}
      {resposta.explicacao ? (
        <Prose>
          <p>{resposta.explicacao}</p>
        </Prose>
      ) : null}
      {resposta.trechos.length > 0 ? (
        <div className="flex flex-wrap gap-2">
          {resposta.trechos.map((trecho) => (
            <SourceChip
              key={trecho.numero}
              numero={trecho.numero}
              remedio={trecho.medicamento}
              secao={trecho.secao}
              onPress={() =>
                onAbrirFonte({
                  medicamento: trecho.medicamento,
                  secao: trecho.secao,
                  frase: fraseDaCitacao(resposta.explicacao, trecho.numero),
                })
              }
            />
          ))}
        </div>
      ) : null}
      {resposta.bulas.length > 0 ? (
        <ProvenanceSeal bulas={resposta.bulas.map((bula) => ({ remedio: bula.medicamento, versao: bula.versao }))} />
      ) : null}
      {resposta.passos.length > 0 ? <ReasoningSteps passos={resposta.passos} nivelTitulo={2} /> : null}
      {trace ? (
        <DemoTrace
          etapas={trace.etapas.map((etapa) => ({ agente: etapa.agente, duracaoMs: etapa.duracao_ms, detalhe: etapa.detalhe }))}
          trechos={trace.trechos}
          ocr={trace.ocr}
        />
      ) : null}
      {sugestoes.length > 0 ? (
        <div className="flex flex-col gap-2">
          <Text variante="rotulo">Perguntar mais</Text>
          <div className="flex flex-wrap gap-2">
            {sugestoes.map((sugestao) => (
              <SuggestionChip key={sugestao} onPress={() => onPerguntar(sugestao)}>
                {sugestao}
              </SuggestionChip>
            ))}
          </div>
        </div>
      ) : null}
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </article>
  );
}
