import { AnswerHeadline } from '@bula-clara/ui';
import type { RespostaNormal } from '../../dados';

export interface BlocoDaRespostaProps {
  pergunta: string;
  resposta: RespostaNormal;
  onPerguntar: (pergunta: string) => void;
}

export function BlocoDaResposta({ pergunta, resposta }: BlocoDaRespostaProps) {
  return (
    <AnswerHeadline pergunta={pergunta} nivel={1}>
      {resposta.frase_resposta}
    </AnswerHeadline>
  );
}
