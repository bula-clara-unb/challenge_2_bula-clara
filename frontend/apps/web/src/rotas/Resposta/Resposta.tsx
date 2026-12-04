import { LoadingStatus } from '@bula-clara/ui';
import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { guardarFonte } from '../../estado/fontes';
import { tentarDeNovo, usePergunta } from '../../estado/respostas';
import { focarTituloPrincipal } from '../../moldura/foco';
import { Moldura, type MolduraProps } from '../../moldura/Moldura';
import { usePerguntarAgora } from '../Perguntar/Perguntar';
import { BlocoDaResposta } from './BlocoDaResposta';
import { Bloqueio } from './Bloqueio';
import { useEtapaDoCarregamento } from './Carregando';
import { Emergencia } from './Emergencia';
import { ErroDaPergunta } from './ErroDaPergunta';
import { SemResposta } from './SemResposta';
import { SuaPergunta } from './SuaPergunta';

function idDoEstado(estado: unknown): string | undefined {
  const id = (estado as { id?: unknown } | null)?.id;
  return typeof id === 'string' ? id : undefined;
}

export function Resposta() {
  const navigate = useNavigate();
  const location = useLocation();
  const id = idDoEstado(location.state);
  const estado = usePergunta(id);
  const perguntarAgora = usePerguntarAgora();
  const etapa = useEtapaDoCarregamento(estado?.situacao === 'carregando', id);
  const sumiu = estado === undefined || estado.situacao === 'cancelada';

  // Recarregou a página (o id não existe mais na memória) ou a pergunta foi cancelada: volta ao início.
  useEffect(() => {
    if (sumiu) navigate('/', { replace: true });
  }, [sumiu, navigate]);

  // Quando a resposta (ou o erro) chega, o foco vai para o título: na resposta normal, a frase-resposta.
  // Carregando, vai para o <main>: a tela chega depois da navegação (rota sob demanda), então o foco
  // da raiz pode ter rodado antes dela existir.
  const situacao = estado?.situacao;
  useEffect(() => {
    if (situacao === 'carregando' || situacao === 'pronta' || situacao === 'erro') focarTituloPrincipal();
  }, [situacao, id]);

  if (sumiu) return null;

  const caixa: MolduraProps['rodape'] = { destino: 'perguntar', onPerguntar: perguntarAgora, rotuloCampo: 'Outra pergunta', exemplo: 'Outra pergunta…' };
  let moldura: Omit<MolduraProps, 'children' | 'titulo'> = { rodape: { destino: 'perguntar' } };
  let conteudo = <SuaPergunta pergunta={estado.pergunta} />;

  if (estado.situacao === 'erro') {
    moldura = { rodape: caixa };
    conteudo = (
      <ErroDaPergunta
        erro={estado.erro}
        onTentarDeNovo={() => {
          // Sem id a tela já está voltando para o início; não há o que repetir.
          if (id === undefined) return;
          navigate('/resposta', { replace: true, state: { id: tentarDeNovo(id) } });
        }}
      />
    );
  } else if (estado.situacao === 'pronta') {
    const { resposta } = estado;
    if (resposta.tipo === 'emergencia') {
      moldura = { faixaDeEmergencia: false, rodape: null };
      conteudo = <Emergencia pergunta={estado.pergunta} resposta={resposta} />;
    } else if (resposta.tipo === 'bloqueio') {
      moldura = { rodape: null };
      conteudo = <Bloqueio pergunta={estado.pergunta} resposta={resposta} />;
    } else if (resposta.tipo === 'sem_resposta') {
      moldura = { rodape: caixa };
      conteudo = <SemResposta pergunta={estado.pergunta} resposta={resposta} />;
    } else {
      moldura = { rodape: caixa };
      conteudo = (
        <BlocoDaResposta
          pergunta={estado.pergunta}
          resposta={resposta}
          onPerguntar={perguntarAgora}
          // O trecho fica na memória da página; o router leva só o id (regra 5, docs/app-web.md, "Ficha").
          onAbrirFonte={(fonte) => navigate('/remedio', { state: { id: guardarFonte(fonte) } })}
        />
      );
    }
  }

  return (
    <Moldura titulo="Resposta" {...moldura}>
      {conteudo}
      {/* Montado o tempo todo: região aria-live que já nasce com texto nem sempre é lida. */}
      <LoadingStatus>{etapa}</LoadingStatus>
    </Moldura>
  );
}
