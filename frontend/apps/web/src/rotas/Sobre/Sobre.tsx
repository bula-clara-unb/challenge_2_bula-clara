import { DisclaimerFooter, Heading, Prose, Switch } from '@bula-clara/ui';
import { useSyncExternalStore } from 'react';
import { useSaude } from '../../dados';
import { mudarContraste, usePreferencias } from '../../estado/preferencias';
import { useFocoAoAbrirSobDemanda } from '../../moldura/focoSobDemanda';
import { Moldura } from '../../moldura/Moldura';

/** Os textos da tela, os mesmos da página Conteúdo e voz/Textos da interface (regra 3). */
export const TEXTOS_DO_SOBRE = {
  oQueE: 'O Bula Clara explica a bula oficial dos remédios com palavras simples. Ele também avisa quando a bula pede cuidado com dois remédios juntos.',
  oQueNaoFaz:
    'Ele não diz que dose tomar, não troca remédio e não dá diagnóstico. Na dúvida, fale com o farmacêutico.',
  deOndeVem:
    'As bulas vêm do Bulário Eletrônico da ANVISA. São as bulas para o paciente. Cada resposta mostra de qual bula veio e a data dela.',
  privacidade1: 'Suas perguntas não ficam guardadas. Nem as respostas.',
  privacidade2:
    'A lista de remédios vai junto com cada pergunta, mas não fica em nenhum servidor. Ela só fica salva neste aparelho se você ligar "Lembrar neste aparelho".',
  contraste: 'Alto contraste',
  contrasteExplicacao: 'Cores mais fortes, para ler melhor.',
} as const;

const CONSULTA_DO_SISTEMA = '(prefers-contrast: more)';

function consulta() {
  return typeof window.matchMedia === 'function' ? window.matchMedia(CONSULTA_DO_SISTEMA) : null;
}

function assinarSistema(avisar: () => void) {
  const c = consulta();
  c?.addEventListener('change', avisar);
  return () => c?.removeEventListener('change', avisar);
}

/** O contraste pedido pelo sistema, acompanhando a mudança com a tela aberta. */
function useContrasteDoSistema() {
  return useSyncExternalStore(assinarSistema, () => consulta()?.matches ?? false, () => false);
}

/** Sobre (#48), carregada sob demanda. O aviso legal vem do /saude: a interface não escreve esse texto (regra 4). */
export default function Sobre() {
  useFocoAoAbrirSobDemanda();
  const { contraste } = usePreferencias();
  // O alto contraste segue a escolha salva; sem escolha, o prefers-contrast do sistema.
  const doSistema = useContrasteDoSistema();
  const ligado = contraste ? contraste === 'alto' : doSistema;
  const { data: saude } = useSaude();
  return (
    <Moldura titulo="Sobre" rodape={{ destino: 'sobre' }}>
      <Heading nivel={1}>Sobre</Heading>
      <Heading nivel={2}>O que é o Bula Clara</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.oQueE}</p>
      </Prose>
      <Heading nivel={2}>O que ele não faz</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.oQueNaoFaz}</p>
      </Prose>
      <Heading nivel={2}>De onde vêm as bulas</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.deOndeVem}</p>
      </Prose>
      <Heading nivel={2}>Privacidade</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.privacidade1}</p>
        <p>{TEXTOS_DO_SOBRE.privacidade2}</p>
      </Prose>
      <Heading nivel={2}>Leitura</Heading>
      <Switch
        isSelected={ligado}
        onChange={(ligado) => mudarContraste(ligado ? 'alto' : 'padrao')}
        descricao={TEXTOS_DO_SOBRE.contrasteExplicacao}
      >
        {TEXTOS_DO_SOBRE.contraste}
      </Switch>
      {saude ? <DisclaimerFooter>{saude.aviso_legal}</DisclaimerFooter> : null}
    </Moldura>
  );
}
