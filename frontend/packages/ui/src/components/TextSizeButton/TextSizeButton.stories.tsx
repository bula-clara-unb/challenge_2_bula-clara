import type { Meta, StoryObj } from '@storybook/react-vite';
import { useState } from 'react';
import { expect, userEvent } from 'storybook/test';
import { TextSizeButton, type EscalaDoTexto } from './TextSizeButton';

function ComEstado() {
  const [escala, setEscala] = useState<EscalaDoTexto>(100);
  return <TextSizeButton escala={escala} onMudar={setEscala} />;
}

const meta = {
  title: 'Componentes/Domínio/TextSizeButton',
  component: TextSizeButton,
  // O "A+" é símbolo; ver a seção Acessibilidade do MDX.
  parameters: { a11y: { config: { rules: [{ id: 'label-content-name-mismatch', enabled: false }] } } },
  args: { escala: 100, onMudar: () => undefined },
} satisfies Meta<typeof TextSizeButton>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Alternando: Story = {
  render: () => <ComEstado />,
  play: async ({ canvas }) => {
    const botao = canvas.getByRole('button', { name: 'Aumentar o texto, agora em 100%' });
    await expect(botao.getBoundingClientRect().height).toBeGreaterThanOrEqual(48);
    await userEvent.click(botao);
    await expect(canvas.getByRole('button', { name: 'Aumentar o texto, agora em 120%' })).toBeInTheDocument();
    await userEvent.click(canvas.getByRole('button'));
    await userEvent.click(canvas.getByRole('button', { name: 'Voltar o texto ao tamanho normal' }));
    await expect(canvas.getByRole('button', { name: 'Aumentar o texto, agora em 100%' })).toBeInTheDocument();
  },
};

export const AltoContraste: Story = {
  name: 'Alto contraste',
  globals: { contraste: 'alto' },
};

export const TextoGrande: Story = {
  name: 'Texto em 140%',
  globals: { escala: '140' },
  args: { escala: 140 },
  play: async ({ canvas }) => {
    // O min-h-alvo cresce com o texto: 48px + 2,5 × (22,4px − 16px) = 64px em 140%.
    const botao = canvas.getByRole('button', { name: 'Voltar o texto ao tamanho normal' });
    await expect(botao.getBoundingClientRect().height).toBeGreaterThanOrEqual(64);
  },
};
