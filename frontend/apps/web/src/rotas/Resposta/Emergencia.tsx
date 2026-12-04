import { DisclaimerFooter, EmergencyCard } from '@bula-clara/ui';
import type { RespostaEmergencia } from '../../dados';
import { SuaPergunta } from './SuaPergunta';

/** A resposta inteira vira o cartão. Nenhum texto aqui é da interface, além do "Ligar" do cartão. */
export function Emergencia({ pergunta, resposta }: { pergunta: string; resposta: RespostaEmergencia }) {
  return (
    <>
      <SuaPergunta pergunta={pergunta} />
      <EmergencyCard
        titulo={resposta.titulo}
        mensagem={resposta.mensagem}
        contatos={resposta.contatos}
        enquantoEspera={resposta.enquanto_espera}
        nivelTitulo={1}
      />
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
