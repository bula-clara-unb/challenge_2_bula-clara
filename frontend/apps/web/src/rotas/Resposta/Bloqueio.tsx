import { DisclaimerFooter, SafetyNotice } from '@bula-clara/ui';
import { useNavigate } from 'react-router';
import type { RespostaBloqueio } from '../../dados';
import { SuaPergunta } from './SuaPergunta';

export function Bloqueio({ pergunta, resposta }: { pergunta: string; resposta: RespostaBloqueio }) {
  const navigate = useNavigate();
  return (
    <>
      <SuaPergunta pergunta={pergunta} />
      <SafetyNotice
        titulo={resposta.titulo}
        mensagem={resposta.mensagem}
        nivelTitulo={1}
        acao={{ rotulo: 'Fazer outra pergunta', onPress: () => navigate('/') }}
      />
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
