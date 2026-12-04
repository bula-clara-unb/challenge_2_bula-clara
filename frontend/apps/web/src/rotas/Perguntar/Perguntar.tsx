import { Heading, SuggestionChip, Text } from '@bula-clara/ui';
import { useNavigate } from 'react-router';
import { fazerPergunta } from '../../estado/respostas';
import { Moldura } from '../../moldura/Moldura';

// Os três exemplos do canvas e do padrão Primeira visita. O último mostra, de propósito, como o Bula Clara recusa
// um pedido de mudança de dose. O app não adivinha o risco: o exemplo vai para a API como qualquer pergunta.
const EXEMPLOS = [
  'Posso tomar ibuprofeno com losartana?',
  'Para que serve a losartana?',
  'Posso dobrar a dose da losartana?',
];

export function usePerguntarAgora() {
  const navigate = useNavigate();
  return (pergunta: string) => navigate('/resposta', { state: { id: fazerPergunta(pergunta) } });
}

export function Perguntar() {
  const perguntarAgora = usePerguntarAgora();
  return (
    <Moldura titulo="Perguntar" rodape={{ destino: 'perguntar', onPerguntar: perguntarAgora }}>
      <Heading nivel={1}>Tire sua dúvida sobre um remédio</Heading>
      <Text>Eu explico a bula oficial da ANVISA com palavras simples.</Text>
      <div className="flex flex-col gap-2">
        <Text variante="apoio">Ou toque num exemplo</Text>
        <div className="flex flex-col items-start gap-2">
          {EXEMPLOS.map((exemplo) => (
            <SuggestionChip key={exemplo} onPress={() => perguntarAgora(exemplo)}>
              {exemplo}
            </SuggestionChip>
          ))}
        </div>
      </div>
    </Moldura>
  );
}
