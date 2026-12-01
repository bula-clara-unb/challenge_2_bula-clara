import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn } from 'storybook/test';
import { TextSizeButton } from '../TextSizeButton';
import { TopBar } from './TopBar';

const meta = {
  title: 'Componentes/Domínio/TopBar',
  component: TopBar,
  // O "A+" é símbolo; ver a seção Acessibilidade do MDX do TextSizeButton.
  parameters: {
    layout: 'fullscreen',
    a11y: { config: { rules: [{ id: 'label-content-name-mismatch', enabled: false }] } },
  },
  args: { inicio: '#inicio', children: <TextSizeButton escala={100} onMudar={() => undefined} /> },
} satisfies Meta<typeof TopBar>;

export default meta;
type Story = StoryObj<typeof meta>;

export const ComONome: Story = {
  name: 'Com o nome',
  play: async ({ canvas }) => {
    await expect(canvas.getByRole('link', { name: 'Bula Clara' })).toBeInTheDocument();
  },
};

export const NaFicha: Story = {
  name: 'Na ficha, com Voltar',
  args: { onVoltar: fn() },
};

export const NaEmergencia: Story = {
  name: 'Na emergência, só o A+',
  args: { semNome: true },
};

export const TextoGrande: Story = {
  name: 'Texto em 140%, 320px',
  globals: { escala: '140' },
  // O addon de viewport não está configurado no projeto: a largura de 320px vem de um quadro em volta da barra.
  decorators: [
    (Story) => (
      <div style={{ width: 320 }}>
        <Story />
      </div>
    ),
  ],
  play: async ({ canvas }) => {
    const topo = canvas.getByRole('banner');
    await expect(topo.scrollWidth).toBeLessThanOrEqual(topo.clientWidth);
  },
};
