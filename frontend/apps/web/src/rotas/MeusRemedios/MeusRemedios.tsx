import { Heading, MedicationList, Text, type RemedioDaLista } from '@bula-clara/ui';
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { listarRemedios } from '../../dados/remedios';
import {
  apagarListaDeRemedios,
  lembrarNesteAparelho,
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

/**
 * Meus remédios (#47). A tela só monta o MedicationList: onde a lista fica guardada (sessionStorage,
 * ou localStorage com o consentimento) é decidido em estado/listaDeRemedios.ts.
 */
export default function MeusRemedios() {
  const [nomes, setNomes] = useState(lerListaDeRemedios);
  const [lembrar, setLembrar] = useState(lembrarNesteAparelho);
  const { data: base = [] } = useQuery({
    queryKey: ['remedios'],
    queryFn: ({ signal }) => listarRemedios(signal),
    staleTime: 5 * 60_000,
  });

  useFocoAoAbrirSobDemanda();

  const cheia = nomes.length >= LIMITE_DE_REMEDIOS;
  // O que vai em medicamentos_em_uso é o nome, que o Identificador da API reconhece ("Acido acetilsalicilico").
  const salvar = (novos: string[]) => setNomes(salvarListaDeRemedios(novos));

  return (
    <Moldura titulo="Meus remédios" rodape={{ destino: 'remedios' }}>
      <Heading nivel={1}>Meus remédios</Heading>
      <Text>Uso esta lista para checar interações em cada pergunta.</Text>
      {cheia ? <Text variante="apoio">{TEXTO_LISTA_CHEIA}</Text> : null}
      <MedicationList
        remedios={paraALista(nomes)}
        opcoes={cheia ? [] : base}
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
