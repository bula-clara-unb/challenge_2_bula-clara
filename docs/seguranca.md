# Segurança e privacidade

O Bula Clara não tem login, conta nem banco de dados. O que ele protege é a **pergunta**: quem pergunta sobre um
remédio revela algo da própria saúde. A regra que guia tudo nesta página vem da [Ética](etica.md): a pergunta, a foto
e o áudio não são guardados e não saem do nosso servidor para nenhum terceiro.

Esta página trata da segurança do sistema. A segurança do **conteúdo** (bloquear emergências, mudança de dose e grupos
especiais, conferir doses contra a bula) é dos agentes de segurança e está em [Agentes](agentes.md).

## As camadas

```mermaid
flowchart TB
    subgraph L1["Navegador"]
        N1["CSP: scripts e conexões só da própria origem e da API<br/>Permissions-Policy: câmera e microfone só do app<br/>texto da API sempre como texto, nunca como HTML<br/>nada de saúde em URL, título, cache ou armazenamento"]
    end
    subgraph L2["Vercel"]
        N2["só arquivos estáticos · HSTS · nosniff · no-referrer<br/>não recebe a pergunta"]
    end
    subgraph L3["VM"]
        N3["ufw: 22, 80, 443 · SSH só por chave, sem root<br/>fail2ban · atualizações de segurança automáticas<br/>chave de deploy presa a um script"]
    end
    subgraph L4["Caddy"]
        N4["TLS · HSTS · só /api/* · corpo até 6 MB<br/>sem cabeçalho Server · sem log de acesso"]
    end
    subgraph L5["API"]
        N5["CORS só da origem do app · limite por IP · fila<br/>contrato com extra=forbid · limites de upload<br/>no-store · log sem conteúdo · /docs desligado"]
    end
    subgraph L6["Contêineres"]
        N6["read_only · cap_drop ALL · no-new-privileges<br/>usuário sem root · rede interna sem saída<br/>limite de memória por serviço"]
    end
    subgraph L7["Cadeia de suprimentos"]
        N7["imagens base por digest · pip --require-hashes<br/>pnpm --frozen-lockfile · Actions fixadas por SHA<br/>Trivy · SHA-256 do GGUF · Dependabot"]
    end
    L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7
```

## Navegador e app

Cabeçalhos que a Vercel manda em todas as páginas (`frontend/vercel.json`):

| Cabeçalho | Valor |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' https://bula-clara.spaincentral.cloudapp.azure.com; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'` |
| `Strict-Transport-Security` | `max-age=31536000` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(self), microphone=(self), geolocation=(), payment=()` |

O `'unsafe-inline'` em `style-src` existe porque o React Aria põe alguns estilos inline nos componentes. O service
worker é registrado por um script externo (`script-defer`), e não inline, para caber no `default-src 'self'`.

Regras do app:

- **Nenhum dado de saúde fica no aparelho sem a pessoa pedir.** As respostas ficam só na memória da página. A URL
  leva só um id, nunca o nome do remédio ou a pergunta. O título da aba não muda com a pergunta. O service worker
  guarda só o shell estático e nunca uma resposta da API.
- **A lista "Meus remédios" é a única exceção, e com consentimento.** Por padrão ela fica no `sessionStorage` (some
  quando a aba fecha). Com "Lembrar neste aparelho" ligado, passa para o `localStorage`; desligar apaga na hora.
- **Texto que vem da API é sempre texto.** Uma resposta do modelo com `<script>` aparece escrita na tela, não roda.
- **O app nunca decide segurança.** Emergência, bloqueio, avisos e aviso legal vêm da API. Uma resposta sem um `tipo`
  conhecido vira o erro genérico, e não uma resposta normal.
- **Nenhum serviço de terceiros.** Fontes empacotadas no build, sem Google Fonts, sem analytics, sem CDN. A voz da
  resposta usa só vozes locais do aparelho, e a pergunta falada nunca passa pela `SpeechRecognition` do navegador.
- Nenhuma chave ou segredo no código do app: tudo o que vai no build é público.

## VM e Caddy

| Controle | Como |
|---|---|
| Firewall | `ufw`: só 22/tcp, 80/tcp, 443/tcp e 443/udp |
| SSH | Só por chave, `PermitRootLogin no`, sem senha; `fail2ban` |
| Atualizações | `unattended-upgrades` diário |
| Deploy | Chave SSH com `command="/usr/local/bin/bula-clara-deploy"`, sem terminal nem redirecionamento. O script é do root e lê o commit da `main` sozinho: quem tem a chave não consegue mandar comando nem arquivo |
| Caddy | Certificado TLS automático, HSTS, `nosniff`, `no-referrer`, sem o cabeçalho `Server`, `404` para tudo fora de `/api/*`, corpo até 6 MB, **sem log de acesso** |

## API

| Controle | Detalhe |
|---|---|
| CORS | Só a origem do app (`BULA_ORIGENS_PERMITIDAS`), só `GET` e `POST`, só `Content-Type`, sem credenciais |
| IP real | O `X-Forwarded-For` só vale quando vem do IP fixo do Caddy |
| Limites | Por IP, fila das rotas pesadas, tamanho e duração dos uploads ([API](api.md#limites-e-fila)) |
| Contrato | Pydantic com `extra="forbid"`: campo a mais é `422`. Não existe parâmetro que pule um agente |
| Imagens | O tamanho é conferido pelo cabeçalho antes de decodificar; bomba de descompressão e proporção absurda são recusadas |
| Áudio | Duração medida antes de transcrever; o arquivo temporário é apagado no fim |
| Cache | `Cache-Control: no-store` em toda resposta, inclusive erros |
| Log | Uma linha por pedido: método, rota **genérica** (`/medicamentos/{remedio_id}`), status e tempo. O log de acesso do uvicorn fica desligado, porque a URL da ficha tem o nome do remédio |
| Depuração | `/docs`, `/openapi.json` e o trace dos agentes só existem com `BULA_DEBUG=1`, que a produção não liga |

## Contêineres

Somente leitura, sem nenhuma capacidade do Linux (o Caddy recebe só a de abrir portas baixas), `no-new-privileges`,
usuário sem root na API e no Ollama (UID 10001), limite de memória por serviço e a rede interna sem saída para a
internet. Os detalhes estão em [Infraestrutura e deploy](infraestrutura.md#dentro-da-vm).

## Cadeia de suprimentos

| Controle | Onde |
|---|---|
| Imagens base fixadas por digest | `python:3.12-slim-bookworm`, `ollama/ollama:0.40.19`, `ubuntu:24.04`, `curlimages/curl`, `caddy:2-alpine` |
| Dependências Python com hash | `pip install --require-hashes` com os locks de `docker/` |
| Dependências do frontend | `pnpm install --frozen-lockfile` |
| Actions fixadas por SHA | Nos workflows de imagens e deploy e no do site |
| Varredura das imagens | Trivy antes do push: CVE `CRITICAL` com correção disponível falha o build |
| Modelo | O GGUF é baixado da Release e conferido com `sha256sum -c` no build |
| Atualizações | Dependabot para pip, npm, Docker e Actions; rebuild semanal das imagens |
| Telemetria | Desligada no Hugging Face, no Chroma, no Ollama (`OLLAMA_NO_CLOUD`) e no Storybook |

## Privacidade

- **Nada é guardado.** Sem banco, sem log com conteúdo, sem cache de resposta.
- **Nada sai para terceiros.** O modelo, os embeddings, o OCR e o Whisper rodam na VM, e a rede interna impede a
  API e o Ollama de falar com a internet.
- **Onde a pergunta é processada.** Num servidor na Espanha (União Europeia), operado pela Microsoft Azure. A Vercel vê
  o endereço IP de quem abre o app, como qualquer site, mas não vê as perguntas.
- **Fotos e áudios de teste não estão no repositório**, porque mostram remédios de uso pessoal e a voz de pessoas.

## Riscos que continuam

- Um ataque com muitos IPs ao mesmo tempo consegue deixar o app lento ou fora do ar. A fila protege a VM, não a
  disponibilidade. A Azure tem uma proteção básica gratuita; para um projeto acadêmico, o risco foi aceito.
- Uma VM só, sem réplica: se ela parar, o app abre, mas não responde ([System design](system-design.md)).
- A segurança do conteúdo depende das regras dos agentes, que cobrem os casos que conhecemos e testamos. Uma pergunta
  perigosa escrita de um jeito que nenhuma regra pega chega ao modelo. Por isso o aviso legal está em toda resposta.
