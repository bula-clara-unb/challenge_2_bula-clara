import { DisclaimerFooter, formatarTelefone, Heading, Prose, Switch } from '@bula-clara/ui';
import { Fragment, useSyncExternalStore } from 'react';
import { useSaude } from '../../dados';
import { mudarContraste, usePreferencias } from '../../estado/preferencias';
import { useFocoAoAbrirSobDemanda } from '../../moldura/focoSobDemanda';
import { Moldura } from '../../moldura/Moldura';

/**
 * Os textos da tela, os do protótipo aprovado (.superpowers/referencias/bula-clara-prototipo.html), que
 * também estão na página Conteúdo e voz/Textos da interface (regra 3). A frase da privacidade mudou em
 * relação ao protótipo: diz onde a pergunta é processada, como o docs/etica.md (#29).
 */
export const TEXTOS_DO_SOBRE = {
  titulo: 'Sobre o Bula Clara',
  oQueE:
    'O Bula Clara lê a bula oficial da ANVISA e explica com palavras simples. Ele não receita, não muda dose e não substitui o médico ou o farmacêutico.',
  acessibilidade: 'Acessibilidade',
  contraste: 'Alto contraste',
  contrasteExplicacao: 'Texto preto puro e bordas fortes em tudo.',
  aumentarLetra: (escala: number) => `Para aumentar a letra, use o botão A+ no topo. Agora: ${escala}%.`,
  privacidade: 'Sua privacidade',
  privacidadeTexto:
    'Não pedimos login. Suas perguntas, fotos e áudios são processados num servidor seguro da Microsoft e não são guardados nem repassados. As fotos são usadas apenas para ler o nome do medicamento. A voz da resposta é gerada no próprio aparelho.',
  emergencia: 'Em caso de emergência',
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

/**
 * Sobre (#48), carregada sob demanda. Os contatos de emergência e o aviso legal vêm do /saude: a interface
 * não escreve texto de segurança (regra 4). Sem o /saude, as duas partes ficam de fora, sem texto no lugar.
 */
export default function Sobre() {
  useFocoAoAbrirSobDemanda();
  const { contraste, escala } = usePreferencias();
  // O alto contraste segue a escolha salva; sem escolha, o prefers-contrast do sistema.
  const doSistema = useContrasteDoSistema();
  const ligado = contraste ? contraste === 'alto' : doSistema;
  const { data: saude } = useSaude();
  return (
    <Moldura titulo="Sobre" rodape={{ destino: 'sobre' }}>
      <Heading nivel={1}>{TEXTOS_DO_SOBRE.titulo}</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.oQueE}</p>
      </Prose>
      <Heading nivel={2}>{TEXTOS_DO_SOBRE.acessibilidade}</Heading>
      <Switch
        isSelected={ligado}
        onChange={(novo) => mudarContraste(novo ? 'alto' : 'padrao')}
        descricao={TEXTOS_DO_SOBRE.contrasteExplicacao}
      >
        {TEXTOS_DO_SOBRE.contraste}
      </Switch>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.aumentarLetra(escala)}</p>
      </Prose>
      <Heading nivel={2}>{TEXTOS_DO_SOBRE.privacidade}</Heading>
      <Prose>
        <p>{TEXTOS_DO_SOBRE.privacidadeTexto}</p>
      </Prose>
      {saude ? (
        <>
          <Heading nivel={2}>{TEXTOS_DO_SOBRE.emergencia}</Heading>
          <Prose>
            <p>
              {saude.contatos_de_emergencia.map((contato, i) => (
                <Fragment key={contato.numero}>
                  {i > 0 ? <br /> : null}
                  {contato.nome}: <strong>{formatarTelefone(contato.numero)}</strong>
                </Fragment>
              ))}
            </p>
          </Prose>
          <DisclaimerFooter>{saude.aviso_legal}</DisclaimerFooter>
        </>
      ) : null}
    </Moldura>
  );
}
