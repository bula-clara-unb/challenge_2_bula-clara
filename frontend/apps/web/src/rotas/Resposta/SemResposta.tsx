import { AnswerHeadline, DisclaimerFooter, Text } from '@bula-clara/ui';
import type { RespostaSemResposta } from '../../dados';

/** Remédio fora da base ou bula sem a informação. Título e explicação vêm do backend. */
export function SemResposta({ pergunta, resposta }: { pergunta: string; resposta: RespostaSemResposta }) {
  return (
    <>
      <AnswerHeadline pergunta={pergunta} nivel={1}>
        {resposta.titulo ?? resposta.mensagem}
      </AnswerHeadline>
      {resposta.titulo ? <Text>{resposta.mensagem}</Text> : null}
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
