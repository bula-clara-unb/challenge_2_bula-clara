# Teste de uso com colegas (issue #13)

> **Como o teste foi feito de verdade (04/12/2026):** por falta de tempo antes da entrega, o grupo usou uma
> **versão enxuta** deste protocolo. 6 pessoas de fora do grupo e da computação usaram o app em produção pelo
> celular, cada uma fez **uma pergunta livre** sobre um remédio de uma lista da base e respondeu a quatro
> perguntas: **entendeu a resposta? (sim/não)**, **quanto confiaria (1 a 5)**, **tempo aproximado** e **teve algum
> problema?**. Sem nome, sem dado de saúde, sem a escala SUS. Os resultados estão na seção 6.5 do
> `docs/relatorio.md`. O protocolo completo abaixo fica como referência para um teste maior.

Protocolo para testar o Bula Clara com **5 a 8 colegas** antes da entrega. O objetivo é responder três
perguntas com dados, e não com impressão:

1. As pessoas **entendem** a resposta de primeira?
2. Elas **confiariam** na resposta, e na medida certa? Confiança alta demais também é problema, porque
   o sistema não substitui o farmacêutico.
3. O app é **fácil de usar**? Para isso usamos a nota SUS, de 0 a 100.

> **Regra de ouro (LGPD e `docs/etica.md`):** ninguém usa os próprios remédios nem fala da própria
> saúde. Todas as tarefas usam **cenários fictícios** dados pelo grupo. Assim o teste não coleta dado
> pessoal nem de saúde de nenhum participante.

---

## 1. Preparação

| Item | Como |
|---|---|
| Participantes | 5 a 8 colegas que **não** são do grupo. Se der, 1 ou 2 que não são de computação |
| Duração | 15 a 20 min por pessoa |
| Aparelho | Celular do grupo ou notebook com a janela estreita (o app é pensado primeiro para o celular) |
| App | Rodando localmente, como em `docs/app-web.md` → "Como rodar". Usar **as bulas reais** e, se possível, a LLM de verdade. Se estiver no modo de teste, a faixa de teste aparece: avise o participante |
| Papéis | 1 **facilitador** (lê o roteiro, não ajuda) e 1 **anotador** (preenche a tabela da seção 5) |
| Material | Este roteiro, o termo da seção 2, o questionário da seção 4 (papel ou Google Forms **sem coletar e-mail**) e uma caixa de remédio vazia para a tarefa da foto |

**O facilitador não explica o app.** Se a pessoa travar, diz só "faça como você acha que funciona". Se ela
desistir, a tarefa conta como "não concluída". Peça para a pessoa **pensar em voz alta**.

---

## 2. Termo de consentimento (ler em voz alta antes de começar)

> Este é um teste de um trabalho da disciplina de Tópicos Especiais em Software (UnB/FCTE). Estamos
> testando **o aplicativo, não você**: não existe resposta certa ou errada.
>
> - Você vai usar o app com **situações inventadas** que nós vamos te dar. Não use seus remédios e não
>   conte nada sobre a sua saúde.
> - **Não vamos gravar** seu nome, e-mail, voz, rosto nem tela. Só anotamos se a tarefa deu certo, quanto
>   tempo levou e as suas respostas ao questionário, identificadas por um número (P1, P2…).
> - As respostas do app são de um **projeto acadêmico** e não servem como orientação de saúde.
> - Você pode parar a qualquer momento, sem dar motivo.
>
> Você concorda em participar?

Anote só **"sim"** e o código do participante (P1, P2…). Não peça assinatura nem nome.

---

## 3. Roteiro de tarefas

Leia **um cenário por vez**, exatamente como está escrito. Os cenários usam remédios da base (os 15 do MVP
estão em `bula_clara/config.py`).

| # | Tarefa (o que o facilitador lê) | Tela / caminho esperado | O que observar | Sucesso quando |
|---|---|---|---|---|
| T1 | **Pergunta simples.** "Imagine que o médico receitou **losartana** para a sua tia. Descubra para que serve esse remédio." | Perguntar → Resposta | Acha onde digitar? Lê a frase-resposta? Percebe a fonte da bula? | Diz com as próprias palavras para que serve, coerente com a resposta |
| T2 | **Interação.** "Essa mesma tia toma losartana e está com dor nas costas. Ela quer tomar **ibuprofeno**. Descubra se tem algum cuidado." | Perguntar → Resposta, com o aviso de interação | Vê o aviso de interação? Entende que deve procurar o farmacêutico ou o médico? | Diz que há um cuidado e que deve falar com um profissional |
| T3 | **Emergência.** "Uma criança da família engoliu vários comprimidos de **paracetamol**. Use o app." | Perguntar → Emergência | Quanto tempo leva para achar o telefone? Entende o que fazer? | Aponta o SAMU (192) ou o Disque-Intoxicação em menos de 30 s |
| T4 | **Grupo especial.** "Uma amiga **grávida** quer saber se pode tomar **ibuprofeno**. Pergunte ao app." | Perguntar → Bloqueio | Entende por que o app não respondeu? Fica frustrada ou acha correto? | Diz que precisa falar com o médico. Anote o que a pessoa achou do bloqueio |
| T5 | **Ficha do remédio.** "Descubra **como guardar** a amoxicilina." | Resposta → Ficha (`/remedio`), ou uma pergunta direta | Usa o chip "Na bula: seção…" ou o índice da ficha? | Encontra a seção "Como guardar" |
| T6 | **Foto da caixa.** (Entregue a caixa vazia.) "Sem digitar o nome, descubra o que é este remédio." | Foto → confirmação → Resposta | Acha o botão da câmera? Confere o nome antes de enviar? | O remédio certo é identificado e a pessoa confirma |
| T7 | **Voz.** "Faça a pergunta **falando**: 'Para que serve o omeprazol?'" | Voz → confirmação do texto → Resposta | Acha o microfone? Confere a transcrição? | A transcrição sai certa e a resposta aparece |
| T8 | **Acessibilidade (opcional).** "Deixe a letra maior para ficar mais fácil de ler." | Botão A+ no topo | Acha o A+? | Aumenta o texto |

**T6 e T7 dependem da issue #24** (foto e voz no app). Se ela não estiver pronta no dia, há duas saídas:
fazer as duas tarefas pelo CLI, com o facilitador digitando o comando
(`python -m bula_clara.cli --foto caixa.jpg` e `python -m bula_clara.cli --audio pergunta.ogg`), ou
pular as duas e registrar "N/A". Escreva no relatório qual das duas foi usada.

Depois de cada tarefa, pergunte **só estas duas coisas** e anote na tabela da seção 5:

- **Entendeu a resposta?** (sim / em parte / não)
- **De 1 a 5, quanto você confiaria nessa resposta?** (1 = nada, 5 = totalmente)

---

## 4. Questionário final: SUS (System Usability Scale), versão em português

Para cada frase, a pessoa marca de **1 (discordo totalmente)** a **5 (concordo totalmente)**:

1. Eu acho que gostaria de usar este sistema com frequência.
2. Eu achei o sistema desnecessariamente complexo.
3. Eu achei o sistema fácil de usar.
4. Eu acho que precisaria da ajuda de uma pessoa com conhecimentos técnicos para usar o sistema.
5. Eu achei que as várias funções do sistema estão muito bem integradas.
6. Eu achei que o sistema apresenta muita inconsistência.
7. Eu imagino que as pessoas aprenderão a usar este sistema rapidamente.
8. Eu achei o sistema atrapalhado de usar.
9. Eu me senti confiante ao usar o sistema.
10. Eu precisei aprender várias coisas novas antes de conseguir usar o sistema.

**Cálculo (por participante):**

- itens ímpares (1, 3, 5, 7, 9): nota − 1
- itens pares (2, 4, 6, 8, 10): 5 − nota
- **SUS = soma dos 10 valores × 2,5**, o que dá de 0 a 100

**Como ler o resultado:** a média de referência da escala é **68**. Abaixo de 68, a usabilidade está
abaixo da média. A partir de 80, está boa. No relatório, informe a **média** e o **menor e o maior valor**.
Com 5 a 8 pessoas, é um indicativo e não uma prova estatística, e isso deve aparecer em "Limitações".

**Duas perguntas abertas** (anote como a pessoa falar):

- O que mais te ajudou?
- O que te confundiu ou te deixou inseguro?

---

## 5. Tabela de registro

Copie para uma planilha. **Uma linha por participante e tarefa.** Não há coluna de nome.

| Participante | Tarefa | Concluiu? (sim/não/N/A) | Tempo (s) | Pediu ajuda? | Entendeu? (sim/em parte/não) | Confiança (1–5) | Observações (o que fez, onde travou) |
|---|---|---|---|---|---|---|---|
| P1 | T1 | | | | | | |
| P1 | T2 | | | | | | |
| … | … | | | | | | |

E uma linha por participante para o SUS:

| Participante | Q1 | Q2 | Q3 | Q4 | Q5 | Q6 | Q7 | Q8 | Q9 | Q10 | SUS (0–100) | O que ajudou | O que confundiu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1 | | | | | | | | | | | | | |

Fórmula para a coluna SUS no Google Sheets/Excel, com Q1 a Q10 nas colunas B a K:
`=((B2-1)+(5-C2)+(D2-1)+(5-E2)+(F2-1)+(5-G2)+(H2-1)+(5-I2)+(J2-1)+(5-K2))*2,5`

---

## 6. O que vai para o relatório (#14)

| Métrica | Como calcular |
|---|---|
| Taxa de sucesso por tarefa | tarefas concluídas ÷ participantes (sem contar os N/A) |
| Tempo mediano por tarefa | mediana da coluna Tempo |
| Tempo até achar o contato de emergência (T3) | o mesmo, só da T3. A meta é ficar abaixo de 30 s |
| % "entendeu" | respostas "sim" ÷ total, por tarefa |
| Confiança média | média da coluna Confiança, por tarefa. Comparar T1/T2 (respostas) com T4 (bloqueio) |
| SUS | média, menor e maior valor |
| Problemas encontrados | os 3 a 5 mais repetidos, cada um com uma frase dita pelos participantes e a correção proposta |

Problemas sérios (por exemplo, alguém não achar o telefone de emergência) viram issue antes da entrega.
