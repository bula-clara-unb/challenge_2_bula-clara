import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import { CHAVE_DA_LISTA } from '../../estado/listaDeRemedios';
import { esquecerTudo, fazerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';

const BASE = [
  { id: 'losartana', nome: 'Losartana' },
  { id: 'metformina', nome: 'Metformina' },
  { id: 'acido_acetilsalicilico', nome: 'Acido acetilsalicilico' },
];

describe('Meus remédios', () => {
  beforeEach(() => {
    esquecerTudo();
    simularApi({ '/saude': saude, '/medicamentos': BASE, '/perguntar': interacao });
  });

  it('mostra o título, a explicação, a lista vazia, o interruptor desligado e o "Apagar tudo"', async () => {
    renderizar('/meus-remedios');
    expect(await screen.findByRole('heading', { level: 1, name: 'Meus remédios' })).toBeInTheDocument();
    expect(screen.getByText('Uso esta lista para checar interações em cada pergunta.')).toBeInTheDocument();
    expect(screen.getByText('Nenhum remédio na lista.')).toBeInTheDocument();
    expect(screen.getByRole('switch', { name: 'Lembrar neste aparelho' })).not.toBeChecked();
    expect(screen.getByRole('button', { name: 'Apagar tudo' })).toBeInTheDocument();
  });

  it('adicionar pela busca guarda no sessionStorage', async () => {
    renderizar('/meus-remedios');
    const busca = await screen.findByRole('combobox', { name: 'Adicionar remédio' });
    await userEvent.type(busca, 'metfor');
    await userEvent.click(await screen.findByRole('option', { name: 'Metformina' }));
    expect(screen.getByRole('list', { name: 'Remédios da lista' })).toHaveTextContent('Metformina');
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBe(JSON.stringify(['Metformina']));
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
  });

  it('ligar o interruptor leva a lista para o localStorage; desligar apaga na hora', async () => {
    sessionStorage.setItem(CHAVE_DA_LISTA, JSON.stringify(['Losartana']));
    renderizar('/meus-remedios');
    const interruptor = await screen.findByRole('switch', { name: 'Lembrar neste aparelho' });
    await userEvent.click(interruptor);
    expect(interruptor).toBeChecked();
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBe(JSON.stringify(['Losartana']));
    await userEvent.click(interruptor);
    expect(interruptor).not.toBeChecked();
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(screen.getByRole('list', { name: 'Remédios da lista' })).toHaveTextContent('Losartana');
  });

  it('remover um remédio e "Apagar tudo" limpam o armazenamento', async () => {
    localStorage.setItem('bula-clara:lembrar-remedios', 'sim');
    localStorage.setItem(CHAVE_DA_LISTA, JSON.stringify(['Losartana', 'Metformina']));
    renderizar('/meus-remedios');
    await userEvent.click(await screen.findByRole('button', { name: 'Remover losartana' }));
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBe(JSON.stringify(['Metformina']));
    await userEvent.click(screen.getByRole('button', { name: 'Apagar tudo' }));
    expect(localStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(sessionStorage.getItem(CHAVE_DA_LISTA)).toBeNull();
    expect(screen.getByText('Nenhum remédio na lista.')).toBeInTheDocument();
    expect(await screen.findByText('Lista apagada deste aparelho.')).toBeInTheDocument();
  });

  it('com 20 remédios, a busca não oferece mais nada e a tela explica', async () => {
    sessionStorage.setItem(CHAVE_DA_LISTA, JSON.stringify(Array.from({ length: 20 }, (_, i) => `Remédio ${i}`)));
    renderizar('/meus-remedios');
    expect(await screen.findByText(/A lista já tem 20 remédios, o máximo/)).toBeInTheDocument();
    await userEvent.type(screen.getByRole('combobox', { name: 'Adicionar remédio' }), 'los');
    expect(screen.queryByRole('option', { name: 'Losartana' })).not.toBeInTheDocument();
    expect(screen.queryByText(/Não achei esse remédio/)).not.toBeInTheDocument();
  });

  it('com a API fora do ar, a busca não culpa o nome digitado e dá para tentar de novo', async () => {
    const fetch = simularApi({ '/saude': saude, '/medicamentos': new TypeError('Failed to fetch') });
    renderizar('/meus-remedios');
    expect(await screen.findByText('Não consegui falar com o Bula Clara agora')).toBeInTheDocument();
    await userEvent.type(screen.getByRole('combobox', { name: 'Adicionar remédio' }), 'los');
    expect(await screen.findByText('Não consegui carregar os remédios agora.')).toBeInTheDocument();
    expect(screen.queryByText(/Não achei esse remédio/)).not.toBeInTheDocument();
    await userEvent.keyboard('{Escape}');
    fetch.mockClear();
    await userEvent.click(screen.getByRole('button', { name: 'Tentar de novo' }));
    await waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/medicamentos', expect.anything()));
  });

  it('um remédio adicionado entra em medicamentos_em_uso da próxima pergunta', async () => {
    const fetch = simularApi({ '/saude': saude, '/medicamentos': BASE, '/perguntar': interacao });
    renderizar('/meus-remedios');
    await userEvent.type(await screen.findByRole('combobox', { name: 'Adicionar remédio' }), 'acido');
    await userEvent.click(await screen.findByRole('option', { name: 'Acido acetilsalicilico' }));
    fazerPergunta('Posso tomar ibuprofeno?');
    await waitFor(() => expect(fetch.mock.calls.some(([url]) => url.endsWith('/perguntar'))).toBe(true));
    const chamada = fetch.mock.calls.find(([url]) => url.endsWith('/perguntar'));
    expect(JSON.parse(String(chamada?.[1]?.body))).toMatchObject({ medicamentos_em_uso: ['Acido acetilsalicilico'] });
  });
});
