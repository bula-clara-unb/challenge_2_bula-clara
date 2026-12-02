import { ArrowClockwise } from '@phosphor-icons/react';
import { Alert, Button, Heading, MedicationList, Text, type RemedioDaLista } from '@bula-clara/ui';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { listarRemedios } from '../../dados/remedios';
import {
  apagarListaDeRemedios,
  lembrarNesteAparelho,
  limparLista,
  LIMITE_DE_REMEDIOS,
  mudarLembrarNesteAparelho,
  salvarListaDeRemedios,
} from '../../estado/escritaDaLista';
import { lerListaDeRemedios } from '../../estado/listaDeRemedios';
import { useFocoAoAbrirSobDemanda } from '../../moldura/focoSobDemanda';
import { Moldura } from '../../moldura/Moldura';

/** O id que o /medicamentos usa para um nome ("Acido acetilsalicilico" -> "acido_acetilsalicilico"). */
function idDoNome(nome: string) {
  return nome.trim().toLocaleLowerCase('pt-BR').replace(/\s+/g, '_');
}

function paraALista(nomes: string[]): RemedioDaLista[] {
  return nomes.map((nome) => ({ id: idDoNome(nome), nome }));
}

export const TEXTO_LISTA_CHEIA = `A lista já tem ${LIMITE_DE_REMEDIOS} remédios, o máximo. Tire um para pôr outro.`;
export const TEXTO_BASE_CARREGANDO = 'Carregando os remédios…';
export const TEXTO_BASE_FORA = 'Não consegui carregar os remédios agora.';

/**
 * Meus remédios (#47). A tela só monta o MedicationList: onde a lista fica guardada (sessionStorage,
 * ou localStorage com o consentimento) é decidido em estado/escritaDaLista.ts.
 */
export default function MeusRemedios() {
  // limparLista junta nomes que só diferem nos espaços, para cada remédio ter um id só na tela.
  const [nomes, setNomes] = useState(() => limparLista(lerListaDeRemedios()));
  const [lembrar, setLembrar] = useState(lembrarNesteAparelho);
  const { data: base = [], isPending, isError, refetch } = useQuery({
    queryKey: ['remedios'],
    queryFn: ({ signal }) => listarRemedios(signal),
    staleTime: 5 * 60_000,
  });

  useFocoAoAbrirSobDemanda();

  const cheia = nomes.length >= LIMITE_DE_REMEDIOS;
  // Sem opção na busca, o texto diz o porquê: lista cheia, base carregando ou API fora. Só sobra o
  // "Não achei esse remédio" (o padrão do componente) quando o nome digitado de fato não está na base.
  const textoSemResultado = cheia
    ? TEXTO_LISTA_CHEIA
    : isPending
      ? TEXTO_BASE_CARREGANDO
      : isError
        ? TEXTO_BASE_FORA
        : undefined;
  // O que vai em medicamentos_em_uso é o nome, que o Identificador da API reconhece ("Acido acetilsalicilico").
  const salvar = (novos: string[]) => setNomes(salvarListaDeRemedios(novos));

  return (
    <Moldura titulo="Meus remédios" rodape={{ destino: 'remedios' }}>
      <Heading nivel={1}>Meus remédios</Heading>
      <Text>Uso esta lista para checar interações em cada pergunta.</Text>
      {cheia ? <Text variante="apoio">{TEXTO_LISTA_CHEIA}</Text> : null}
      {isError ? (
        <>
          <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Não consegui falar com o Bula Clara agora">
            Tente de novo em alguns minutos. Se a dúvida não pode esperar, fale com o farmacêutico.
          </Alert>
          <div>
            <Button variante="secundaria" icone={ArrowClockwise} onPress={() => void refetch()}>
              Tentar de novo
            </Button>
          </div>
        </>
      ) : null}
      <MedicationList
        remedios={paraALista(nomes)}
        opcoes={cheia ? [] : base}
        textoSemResultado={textoSemResultado}
        onAdicionar={(remedio) => salvar([...nomes, remedio.nome])}
        onRemover={(id) => salvar(nomes.filter((nome) => idDoNome(nome) !== id))}
        lembrar={lembrar}
        onLembrarChange={(ligado) => {
          mudarLembrarNesteAparelho(ligado);
          setLembrar(lembrarNesteAparelho());
        }}
        onApagarTudo={() => {
          apagarListaDeRemedios();
          setNomes([]);
        }}
      />
    </Moldura>
  );
}
