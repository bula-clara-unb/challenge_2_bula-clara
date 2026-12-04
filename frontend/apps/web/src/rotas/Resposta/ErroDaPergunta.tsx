import { ArrowClockwise } from '@phosphor-icons/react';
import { Alert, Button, DisclaimerFooter } from '@bula-clara/ui';
import { useSaude, type TipoDeErro } from '../../dados';

/** Os erros da página Padrões/Erros. A faixa de emergência continua na tela nos dois. */
export function ErroDaPergunta({ erro, onTentarDeNovo }: { erro: TipoDeErro; onTentarDeNovo: () => void }) {
  const { data: saude } = useSaude();
  if (erro === 'rede') {
    return (
      <>
        <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Não consegui falar com o Bula Clara agora">
          Tente de novo em alguns minutos. Se a dúvida não pode esperar, fale com o farmacêutico.
        </Alert>
        <div>
          <Button variante="secundaria" icone={ArrowClockwise} onPress={onTentarDeNovo}>
            Tentar de novo
          </Button>
        </div>
      </>
    );
  }
  // Fora do formato: nenhum aviso de segurança pela metade. O aviso legal vem do /saude, nunca da interface.
  return (
    <>
      <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Não consegui montar a resposta com segurança">
        O farmacêutico pode te ajudar.
      </Alert>
      {saude ? <DisclaimerFooter>{saude.aviso_legal}</DisclaimerFooter> : null}
    </>
  );
}
