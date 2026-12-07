import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ErroDoCliente } from '../dados/cliente';
import Captura, { perguntaDaFoto } from './Captura';

// A API de captura é simulada: estes testes conferem só o fluxo (o que manda ou não a pergunta).
const api = vi.hoisted(() => ({ lerCaixa: vi.fn(), transcrever: vi.fn() }));
vi.mock('../dados/captura', () => api);

// A câmera e o gravador de verdade dependem do navegador; aqui, um botão entrega o arquivo.
vi.mock('@bula-clara/ui', async (original) => ({
  ...(await original<typeof import('@bula-clara/ui')>()),
  CameraCapture: ({ onFoto, onFechar, lendo }: { onFoto: (f: Blob) => void; onFechar: () => void; lendo?: boolean }) => (
    <>
      <h1>Fotografar a caixa</h1>
      <button disabled={lendo} onClick={() => onFoto(new Blob(['foto'], { type: 'image/jpeg' }))}>Tirar foto</button>
      <button onClick={onFechar}>Fechar</button>
    </>
  ),
  VoiceRecorder: ({ onGravacao }: { onGravacao: (a: Blob) => void }) => (
    <>
      <h1>Pergunta falada</h1>
      <button onClick={() => onGravacao(new Blob(['voz'], { type: 'audio/webm' }))}>Parar</button>
    </>
  ),
}));

const LEITURA = {
  medicamento: { id: 'losartana', nome: 'Losartana' },
  candidatos: [],
  concentracoes: ['50mg'],
  fora_da_base: false,
  mensagem: 'Identifiquei na foto: losartana (50mg).',
};

function montar(tipo: 'foto' | 'voz', container?: HTMLElement) {
  const props = { tipo, onPerguntar: vi.fn(), onFechar: vi.fn(), onDigitar: vi.fn() };
  // O erro de rede usa o aviso legal do /saude (react-query): sem rede no teste, ele só não aparece.
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false, enabled: false } } });
  render(
    <QueryClientProvider client={cliente}>
      <Captura {...props} />
    </QueryClientProvider>,
    container ? { container } : undefined,
  );
  return props;
}

describe('Captura (#49)', () => {
  beforeEach(() => {
    api.lerCaixa.mockReset().mockResolvedValue(LEITURA);
    api.transcrever.mockReset().mockResolvedValue({ texto: ' Posso tomar ibuprofeno com losartana? ', duracao_s: 3 });
  });

  it('ao montar, põe o foco no título (a tela é lazy: a Moldura não acharia o h1 a tempo)', () => {
    const conteudo = document.body.appendChild(document.createElement('main'));
    conteudo.id = 'conteudo';
    montar('foto', conteudo);
    expect(screen.getByRole('heading', { name: 'Fotografar a caixa' })).toHaveFocus();
    conteudo.remove();
  });

  it('"Gravar de novo" devolve o foco ao título do gravador', async () => {
    api.transcrever.mockResolvedValue({ texto: '  ', duracao_s: 1 });
    const conteudo = document.body.appendChild(document.createElement('main'));
    conteudo.id = 'conteudo';
    montar('voz', conteudo);
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Gravar de novo' }));
    expect(screen.getByRole('heading', { name: 'Pergunta falada' })).toHaveFocus();
    conteudo.remove();
  });

  it('foto: "sim" manda a pergunta sobre o remédio lido, e só ele', async () => {
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    expect(await screen.findByRole('dialog', { name: 'Losartana 50mg' })).toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Sim, perguntar sobre ele' }));
    expect(p.onPerguntar).toHaveBeenCalledExactlyOnceWith('Para que serve losartana?');
  });

  it('foto: enquanto a API lê, a câmera fica em espera; com a leitura, volta (#66)', async () => {
    let entregar: (leitura: typeof LEITURA) => void = () => undefined;
    api.lerCaixa.mockReturnValue(new Promise((ok) => (entregar = ok)));
    montar('foto');
    const tirar = screen.getByRole('button', { name: 'Tirar foto' });
    await userEvent.click(tirar);
    expect(tirar).toBeDisabled();
    entregar(LEITURA);
    expect(await screen.findByRole('dialog', { name: 'Losartana 50mg' })).toBeInTheDocument();
    expect(tirar).toBeEnabled();
  });

  it('foto: "não, vou digitar" não manda pergunta', async () => {
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Não, vou digitar o nome' }));
    expect(p.onDigitar).toHaveBeenCalledOnce();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('foto: remédio fora da base não culpa a foto e oferece digitar (#66)', async () => {
    api.lerCaixa.mockResolvedValue({ ...LEITURA, medicamento: null, concentracoes: [], fora_da_base: true });
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    expect(await screen.findByRole('dialog', { name: 'Esse remédio ainda não está no Bula Clara' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Digitar o nome' }));
    expect(p.onDigitar).toHaveBeenCalledOnce();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('foto: nada lido oferece outra foto, sem perguntar', async () => {
    api.lerCaixa.mockResolvedValue({ ...LEITURA, medicamento: null, concentracoes: [] });
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    expect(await screen.findByRole('dialog', { name: 'Não consegui ler o nome na foto' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Tirar outra foto' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('foto: fechar a câmera não manda pergunta', async () => {
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Fechar' }));
    expect(p.onFechar).toHaveBeenCalledOnce();
    expect(api.lerCaixa).not.toHaveBeenCalled();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('voz: "sim" manda o texto confirmado', async () => {
    const p = montar('voz');
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    await screen.findByRole('dialog', { name: '“Posso tomar ibuprofeno com losartana?”' });
    expect(p.onPerguntar).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Sim, perguntar' }));
    expect(p.onPerguntar).toHaveBeenCalledExactlyOnceWith('Posso tomar ibuprofeno com losartana?');
  });

  it('voz: "não, vou escrever" e Esc não mandam pergunta', async () => {
    const p = montar('voz');
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    await screen.findByRole('dialog');
    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    await userEvent.click(await screen.findByRole('button', { name: 'Não, vou escrever' }));
    expect(p.onDigitar).toHaveBeenCalledOnce();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('voz: nada entendido não deixa perguntar', async () => {
    api.transcrever.mockResolvedValue({ texto: '  ', duracao_s: 1 });
    const p = montar('voz');
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    expect(await screen.findByRole('dialog', { name: 'Não consegui entender a gravação' })).toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('API fora do ar: mostra o erro e não pergunta', async () => {
    api.lerCaixa.mockRejectedValue(new ErroDoCliente('rede', 'caiu'));
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    expect(await screen.findByText('Não consegui falar com o Bula Clara agora')).toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('foto que a API recusa (4xx): oferece outra foto, sem o erro da pergunta e sem perguntar', async () => {
    api.lerCaixa.mockRejectedValue(new ErroDoCliente('formato', 'A API respondeu 422'));
    const p = montar('foto');
    await userEvent.click(screen.getByRole('button', { name: 'Tirar foto' }));
    expect(await screen.findByRole('dialog', { name: 'Não consegui ler o nome na foto' })).toBeInTheDocument();
    expect(screen.queryByText('Não consegui montar a resposta com segurança')).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Tirar outra foto' }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('áudio que a API não consegue ler (4xx): oferece gravar de novo, sem perguntar', async () => {
    api.transcrever.mockRejectedValue(new ErroDoCliente('formato', 'A API respondeu 422'));
    const p = montar('voz');
    await userEvent.click(screen.getByRole('button', { name: 'Parar' }));
    expect(await screen.findByRole('dialog', { name: 'Não consegui entender a gravação' })).toBeInTheDocument();
    expect(screen.queryByText('Não consegui montar a resposta com segurança')).not.toBeInTheDocument();
    expect(p.onPerguntar).not.toHaveBeenCalled();
  });

  it('a pergunta da foto sai sem artigo', () => {
    expect(perguntaDaFoto('Tylenol Sinus')).toBe('Para que serve tylenol sinus?');
  });
});
