# Ética, Segurança e LGPD - Bula Clara

Este documento detalha como o projeto Bula Clara implementa os princípios éticos de **Safety by Design**, garantindo a privacidade do usuário (LGPD) e a segurança do paciente (Não-Maleficência).

### 1. Privacidade e Proteção de Dados (LGPD Art. 11)
*  **Dados Sensíveis:** Os medicamentos informados revelam condições de saúde.
*  **Decisão:** Tudo é processado num servidor do próprio projeto. A LLM (Qwen2.5-1.5B com o LoRA do grupo, servido pelo Ollama), os embeddings, o OCR e a transcrição rodam nele, e nenhuma API de terceiros recebe a pergunta, a foto ou o áudio. Esse servidor não tem saída para a internet: mesmo por engano, ele não consegue mandar dados para fora (`docs/docker.md`). Não há login, e o histórico é volátil (fica em memória), sem banco de dados. Os logs registram só a rota, o status e o tempo de cada pedido, nunca a pergunta ou o nome do remédio.
*  **Onde fica o servidor:** em produção, numa máquina virtual na Microsoft Azure, na região Spain Central (Espanha, União Europeia). A Microsoft opera o hardware, mas não recebe os dados como serviço: ela é operadora no sentido da LGPD. Como os dados saem do Brasil para serem processados, isso é uma transferência internacional (LGPD, art. 33). Os dados ficam num país da União Europeia, sob a GDPR, e não são guardados lá. O app em si (as telas) é entregue pela Vercel, que vê o endereço IP de quem abre a página, como qualquer site, mas nunca recebe as perguntas: o navegador fala direto com o nosso servidor. Para quem usa, a página Sobre resume em uma frase: "Não pedimos login. Suas perguntas, fotos e áudios são processados num servidor seguro da Microsoft e não são guardados nem repassados. As fotos são usadas apenas para ler o nome do medicamento. A voz da resposta é gerada no próprio aparelho." No desenvolvimento, quem roda o projeto com `docker compose` processa tudo na própria máquina.
*  **Lista "Meus remédios" na interface:** a lista de remédios que a pessoa usa vai junto com cada pergunta para a API, porque é assim que as interações são checadas. O servidor não guarda essa lista. Por padrão, ela também some do navegador quando a página é fechada. Se a pessoa quiser não precisar digitar tudo de novo, pode ligar a opção "Lembrar neste aparelho". Aí a lista fica salva só no próprio navegador (`localStorage`), nunca num servidor ou banco de dados. A opção começa desligada, explica o que faz antes de ser ligada (consentimento explícito, LGPD art. 11) e vem com o botão "Apagar tudo" sempre visível. Desligar a opção apaga a lista do aparelho na hora. As respostas e o histórico de perguntas nunca são salvos.

*  **Foto da caixa e voz (#24):** a foto e o áudio são processados no servidor do projeto (OCR com Tesseract e transcrição com Whisper, os dois rodando nele) e descartados logo depois: nada é salvo nem enviado a terceiros. Há limites de tamanho (foto até 5 MB, áudio até 60 s e 2 MB).
*  **Resposta falada, sem terceiros:** o gTTS foi retirado do padrão, porque manda o texto da resposta (com o nome do remédio) para o Google. O app web fala com as vozes do próprio aparelho (`speechSynthesis` com `localService: true`), e o botão Ouvir some se não houver voz em português. O `/falar` da API usa a voz offline do sistema (`pyttsx3`) e apaga o áudio gerado logo depois de enviá-lo. O gTTS continua no código só para quem rodar a CLI no próprio computador e pedir com `BULA_TTS=gtts`.
*  **Confirmação antes de responder (risco R3):** a leitura da foto e a transcrição do áudio são mostradas à pessoa ("É esse o remédio?", "Entendi: ... Está certo?") antes de qualquer resposta. Os endpoints `/ler-caixa` e `/transcrever` só leem; a pergunta só vai para o pipeline depois da confirmação, pelo `/perguntar`.

## 2. Segurança do Paciente (Agentes de Segurança)
A segurança não depende do LLM (probabilístico), mas de regras determinísticas e auditáveis no arquivo 'bula_clara/agentes/seguranca.py'.

### 2.1. Agente de Segurança (Pré-LLM)
Atua antes do modelo generativo para bloquear riscos iminentes:
* **Emergências:** Overdose, intoxicação, crianças que ingeriram, reações graves. Resposta imediata com SAMU (192) e Disque-Intoxicação (0800-722-6001).
* **Autolesão:** Detecção de ideação suicida com encaminhamento para o CW (188).
* **Alteração de Dose:** Perguntas sobre dobrar a dose, parar ou trocar remédio são **bloqueadas** com encaminhamento ao médico. (Antes, apenas alertava; agora bloqueia para evitar uso como prescrição).
* **Grupos Especiais:** Gestantes, lactantes, crianças e idosos têm a resposta bloqueada e são encaminhados ao profissional de saúde, pois a bula genérica não cobre o risco individual.

### 2.2. Agente de Segurança (Pós-LLM)
Valida a resposta do LLM para evitar alucinações (R1):
* **Detector de Alucinação de Dose:** Se o LLM citar uma dose (ex: "500mg") que não está no texto da bula recuperada, o sistema aciona um alerta.
* **Citação Obrigatória:** Se a resposta não contiver citações (ex: '[1]'), o sistema marca como problema.
* **Detector de Alucinação Textual:** Frases de risco (ex: "não tome com", "pode causar morte") que não estão no contexto recuperado são sinalizadas.

## 3. Transparência e Confiabilidade
* **RAG Obrigatório:** O LLM só é chamado se houver trechos da bula recuperados. Caso contrário, responde "não encontrei na bula".
* **Aviso Legal:** A função 'finalizar' garante que o aviso legal (`⚠️ Projeto acadêmico...`) apareça em todas as respostas, inclusive nas bloqueadas por segurança.
* **Prompt Ético:** O prompt de sistema instrui a LLM a nunca recomendar, aumentar, reduzir, trocar ou suspender doses.

## 4. Inclusão e Justiça (R8)
* **Busca Tolerante:** O Agente Identificador usa 'difflib' e o dicionário 'APELIDOS' para aceitar erros de digitação e nomes populares (ex: "novalgina" -> "dipirona"), garantindo que idosos e pessoas com baixa escolaridade não sejam excluídos.
