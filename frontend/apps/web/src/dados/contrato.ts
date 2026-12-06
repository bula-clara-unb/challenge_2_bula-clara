// O contrato com a API (docs/app-web.md, seção Contrato). Os mesmos campos de bula_clara/contrato.py.
// Os cenários gravados em e2e/cenarios passam por aqui e pelo Pydantic: se um lado mudar, o CI quebra.
// zod/mini: a mesma validação, com bem menos JavaScript (o app tem 155 KB de orçamento inicial).
import { z } from 'zod/mini';

/** Campo que o backend manda como null quando não tem: vira undefined, como na spec. */
function opcional<T extends z.ZodMiniType>(esquema: T) {
  return z.pipe(
    z.nullish(esquema),
    z.transform((valor: z.output<T> | null | undefined) => valor ?? undefined),
  );
}

const esquemaContato = z.strictObject({
  numero: z.string(),
  nome: z.string(),
  detalhe: opcional(z.string()),
});

export const esquemaSaude = z.strictObject({
  ok: z.boolean(),
  llm: z.string(),
  dados_de_exemplo: z.boolean(),
  aviso_legal: z.string(),
  // Os contatos da tela Sobre, na ordem certa. A interface não escreve texto de segurança (regra 4).
  contatos_de_emergencia: z.array(esquemaContato),
});

const esquemaTrecho = z.strictObject({
  numero: z.int().check(z.minimum(1)),
  medicamento: z.string(),
  secao: z.int().check(z.minimum(1), z.maximum(9)),
});

const esquemaInteracao = z.union([
  z.strictObject({
    remedios: z.tuple([z.string(), z.string()]),
    secao: z.enum(['contraindicacao', 'precaucoes_interacoes']),
    evidencia: z.strictObject({ frase: z.string(), remedio: z.string() }),
  }),
  z.strictObject({
    remedios: z.tuple([z.string(), z.string()]),
    secao: z.null(),
  }),
]);

const esquemaTrace = z.strictObject({
  etapas: z.array(z.strictObject({ agente: z.string(), duracao_ms: z.number(), detalhe: opcional(z.string()) })),
  trechos: opcional(
    z.array(
      z.strictObject({ remedio: z.string(), secao: z.string(), texto: z.string(), pontuacao: opcional(z.number()) }),
    ),
  ),
  ocr: opcional(z.string()),
});

const esquemaNormal = z.strictObject({
  tipo: z.literal('resposta'),
  categoria_risco: z.null(),
  frase_resposta: z.string().check(z.minLength(1)),
  explicacao: z.string(),
  avisos: z.array(z.string()),
  medicamentos: z.array(z.string()),
  considerados_da_lista: z.array(z.string()),
  interacoes: z.array(esquemaInteracao),
  trechos: z.array(esquemaTrecho),
  bulas: z.array(z.strictObject({ medicamento: z.string(), versao: z.nullable(z.string()) })),
  passos: z.array(z.string()),
  aviso_legal: z.string(),
  trace: opcional(esquemaTrace),
});

const esquemaEmergencia = z.strictObject({
  tipo: z.literal('emergencia'),
  categoria_risco: z.literal('emergencia'),
  titulo: z.string(),
  mensagem: z.string(),
  contatos: z.array(esquemaContato).check(z.minLength(1)),
  enquanto_espera: opcional(z.strictObject({ titulo: z.string(), texto: z.string() })),
  aviso_legal: z.string(),
});

const esquemaBloqueio = z.strictObject({
  tipo: z.literal('bloqueio'),
  categoria_risco: z.enum(['alteracao_dose', 'grupo_especial']),
  titulo: z.string(),
  mensagem: z.string(),
  aviso_legal: z.string(),
});

const esquemaSemResposta = z.strictObject({
  tipo: z.literal('sem_resposta'),
  categoria_risco: z.null(),
  motivo: z.enum(['remedio_nao_identificado', 'sem_informacao']),
  titulo: opcional(z.string()),
  mensagem: z.string(),
  aviso_legal: z.string(),
});

export const esquemaResposta = z.discriminatedUnion('tipo', [
  esquemaNormal,
  esquemaEmergencia,
  esquemaBloqueio,
  esquemaSemResposta,
]);

export const esquemaFicha = z.strictObject({
  medicamento: z.string(),
  versao: z.nullable(z.string()),
  secoes: z.array(
    z.strictObject({ numero: z.int().check(z.minimum(1), z.maximum(9)), pergunta: z.string(), texto: z.string() }),
  ),
});

export const esquemaRemedioDaBase = z.strictObject({ id: z.string(), nome: z.string() });

/** POST /ler-caixa (#24): só a leitura da foto. `medicamento` é null quando nada foi reconhecido. */
export const esquemaLeituraDaCaixa = z.strictObject({
  medicamento: z.nullable(esquemaRemedioDaBase),
  candidatos: z.array(esquemaRemedioDaBase),
  concentracoes: z.array(z.string()),
  // Opcional: uma API ainda sem o campo (deploy fora de ordem) continua valendo, como "não está fora da base".
  fora_da_base: z.optional(z.boolean()),
  mensagem: z.string(),
});

/** POST /transcrever (#24): só o texto entendido do áudio. */
export const esquemaTranscricao = z.strictObject({ texto: z.string(), duracao_s: z.number() });

export type Saude = z.infer<typeof esquemaSaude>;
export type Resposta = z.infer<typeof esquemaResposta>;
export type RespostaNormal = z.infer<typeof esquemaNormal>;
export type RespostaEmergencia = z.infer<typeof esquemaEmergencia>;
export type RespostaBloqueio = z.infer<typeof esquemaBloqueio>;
export type RespostaSemResposta = z.infer<typeof esquemaSemResposta>;
export type Interacao = z.infer<typeof esquemaInteracao>;
export type Ficha = z.infer<typeof esquemaFicha>;
export type RemedioDaBase = z.infer<typeof esquemaRemedioDaBase>;
export type LeituraDaCaixa = z.infer<typeof esquemaLeituraDaCaixa>;
export type Transcricao = z.infer<typeof esquemaTranscricao>;

/** O mesmo max_length da pergunta no contrato da API (bula_clara/contrato.py). */
export const LIMITE_DA_PERGUNTA = 500;

export interface PerguntaEnviada {
  pergunta: string;
  medicamentos_em_uso: string[];
}
