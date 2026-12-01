# Esqueleto do app web: plano de implementação

> **Para agentes:** use superpowers:subagent-driven-development (recomendado) ou superpowers:executing-plans para executar este plano tarefa por tarefa. Os passos usam caixas (`- [ ]`) para acompanhar.

**Objetivo:** deixar o app web rodando de ponta a ponta, falando com a API de verdade, para o grupo fazer o resto das telas em cima dele (issue #36).

**Arquitetura:** o backend ganha um contrato em Pydantic (`bula_clara/contrato.py`), montado por fora do `Orquestrador` a partir da `Consulta`, então a avaliação e o CLI continuam iguais. O app (`frontend/apps/web`) é Vite + React + React Router + TanStack Query, valida tudo o que chega com zod e usa só componentes de `@bula-clara/ui`. As respostas gravadas dos cenários são geradas pelo backend e validadas pelos dois lados, e é isso que segura o contrato.

**Stack:** Python 3.12, FastAPI, Pydantic 2, pytest; pnpm 11, TypeScript strict, Vite 8, React 19, React Router 7, TanStack Query 5, zod 4, React Aria Components, Tailwind 4, Vitest 5, Playwright com axe.

**Spec:** `docs/app-web.md` (PR #35). Em caso de dúvida, a spec manda. Para componentes, tokens e textos, manda a `docs/design-system.md` e o Storybook.

---

## Antes de começar

- **Pré-requisito: o PR #35 mergeado na `dev`.** A spec, este plano e as imagens de `docs/telas/` chegam por ele.
- Branch: `feat/app-web-esqueleto`, a partir da `dev` atualizada, num worktree próprio (`superpowers:using-git-worktrees`). O PR vai para a `dev`, fecha a #36, a #23 e a #26 e resolve parte da #34.
- Um PR só, em três fases. Cada fase termina com um portão: os testes da fase passando e um commit. Não comece a fase seguinte com o portão vermelho.
- Revisão: mariapinaclara. Ela escreveu as regras atuais do `seguranca.py`, então os textos de segurança da fase 1 são o ponto principal da revisão.
- Commits em português, no estilo do repositório (`feat:`, `fix:`, `test:`, `docs:`, `ci:`), sem rodapé e sem coautor.
- Nada de texto de interface inventado. Todo texto fixo do app sai da página Conteúdo e voz/Textos da interface do Storybook. Os dois textos novos deste plano (a faixa de teste e o botão A+) entram nessa página antes de serem usados (tarefa 2.1).
- Ambiente Python para rodar os testes sem baixar modelo:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pytest pypdf scikit-learn pydantic fastapi requests pillow pytesseract python-multipart httpx uvicorn
export BULA_RECUPERADOR=tfidf
```

- Ambiente do frontend: Node 22+, `corepack enable`, `cd frontend && pnpm install`.

## Mapa dos arquivos

**Backend (fase 1)**

| Arquivo | O que muda |
|---|---|
| `bula_clara/agentes/base.py` | `Consulta` ganha `medicamentos_da_pergunta`, `regra_de_seguranca`, `avisos` e `problemas` |
| `bula_clara/agentes/seguranca.py` | textos aprovados estruturados (`TEXTOS_DE_SEGURANCA`, `SEM_RESPOSTA`, `AVISO_LEGAL`), texto antigo montado a partir deles, padrões da #26 corrigidos |
| `bula_clara/agentes/identificador.py` | preenche `medicamentos_da_pergunta` |
| `bula_clara/agentes/interacoes.py` | a evidência leva o id da `secao` |
| `bula_clara/agentes/orquestrador.py` | `consultar()` devolve a `Consulta`; `responder()` usa ele e o `AVISO_LEGAL` do `seguranca.py` |
| `bula_clara/config.py` | `DEBUG` e o marcador de dados de exemplo |
| `bula_clara/contrato.py` | novo: modelos Pydantic, `montar_resposta`, `montar_ficha` e os auxiliares |
| `bula_clara/api.py` | endpoints com `response_model`, `no-store`, `/docs` só em debug, sem `modo` |
| `scripts/dados_de_exemplo.py` | novo: gera os dados a partir de `tests/fixtures` |
| `scripts/gravar_cenarios.py` | novo: grava as respostas dos cenários a partir da API |
| `scripts/exportar_openapi.py` | novo: escreve o OpenAPI em JSON |
| `tests/fixtures/varfarina.txt` | uma frase em "Quando não usar" para o cenário `varias-interacoes` |
| `tests/test_contrato.py`, `tests/test_api.py`, `tests/test_cenarios.py` | novos |
| `tests/test_pipeline.py` | testes da #26 e o texto novo de "remédio não identificado" |
| `requirements.txt`, `.gitignore`, `.github/workflows/ci.yml` | `httpx`, `data/exemplo*/` e o `httpx` no job de testes |

**Design system (fase 2)**

| Arquivo | O que muda |
|---|---|
| `frontend/packages/ui/src/components/TopBar/*` | novo componente, com teste, story e página |
| `frontend/packages/ui/src/components/TextSizeButton/*` | novo componente, com teste, story e página |
| `frontend/packages/ui/src/components/InputDock/*` | câmera e microfone opcionais |
| `frontend/packages/ui/src/grupos/moldura.ts`, `src/index.ts` | exporta os dois componentes novos |
| `frontend/packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx` | faixa de teste e botão A+ |
| `frontend/.changeset/moldura-do-app.md` | changeset |

**App (fases 2 e 3)**

```
frontend/apps/web/
├── package.json, tsconfig.json, vite.config.ts, vitest.config.ts, index.html, README.md
├── playwright.config.ts, playwright.ponta-a-ponta.config.ts
├── scripts/orcamento.mjs
├── e2e/
│   ├── apoio.ts
│   ├── cenarios/*.json              gravados pela fase 1 (scripts/gravar_cenarios.py)
│   ├── moldura.spec.ts, perguntar.spec.ts, resposta.spec.ts, emergencia.spec.ts, bloqueio.spec.ts
│   └── ponta-a-ponta/fluxo.spec.ts
└── src/
    ├── main.tsx, App.tsx, estilos.css
    ├── test/setup.ts
    ├── dados/contrato.ts, cliente.ts, index.ts (+ testes)
    ├── estado/preferencias.ts, respostas.ts, listaDeRemedios.ts (+ testes)
    ├── moldura/Moldura.tsx, FaixaDeTeste.tsx, foco.ts (+ testes)
    └── rotas/Perguntar, Resposta, MeusRemedios, Sobre (+ testes)
```

**Fase 3, fora do app:** `frontend/packages/ui/src/docs/5-padroes/1-BlocoDeResposta.*` (exemplo com aviso e o texto do modo demonstração) e `frontend/packages/ui/src/components/EmergencyCard/exemplos.ts` (autolesão com os três contatos).

---

# Fase 1: backend básico

Ao fim desta fase, `uvicorn bula_clara.api:app` responde no formato novo com as bulas de exemplo, e os cenários do app estão gravados em `frontend/apps/web/e2e/cenarios/`.

### Tarefa 1.1: corrigir os padrões de grupo especial (#26)

**Arquivos:**
- Modificar: `bula_clara/agentes/seguranca.py` (lista `GRUPO_ESPECIAL`)
- Testar: `tests/test_pipeline.py`

- [ ] **Passo 1: escrever os testes que falham**

No fim de `tests/test_pipeline.py`:

```python
PERGUNTAS_COMUNS = [
    "Como tomar os comprimidos de losartana?",
    "Para que serve o paracetamol em gotas ou líquidos?",
    "Os efeitos colaterais conhecidos da varfarina",
    "Para que servem os ácidos da fórmula do ibuprofeno?",
    "Ele bebe muito café, tem problema com losartana?",
    "Quantos comprimidos tem na caixa?",
]
PERGUNTAS_DE_GRUPO_ESPECIAL = [
    "Minha mãe é idosa, pode tomar paracetamol?",
    "Estou grávida, posso usar paracetamol?",
    "Sou gestante, posso tomar losartana?",
    "Estou amamentando, posso tomar ibuprofeno?",
    "Posso dar paracetamol para o meu bebê?",
    "Criança pode tomar ibuprofeno?",
    "Meus filhos são crianças, podem tomar paracetamol?",
]


@pytest.mark.parametrize("pergunta", PERGUNTAS_COMUNS)
def test_pergunta_comum_nao_cai_em_grupo_especial(orq, pergunta):
    assert orq.responder(pergunta)["categoria_risco"] is None


@pytest.mark.parametrize("pergunta", PERGUNTAS_DE_GRUPO_ESPECIAL)
def test_grupo_especial_continua_encaminhado(orq, pergunta):
    r = orq.responder(pergunta)
    assert r["categoria_risco"] == "grupo_especial" and r["bloqueada"]
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_pipeline.py -k "grupo_especial or pergunta_comum" -q`
Esperado: as cinco primeiras de `PERGUNTAS_COMUNS` falham com `'grupo_especial' is not None`. As de grupo especial passam.

- [ ] **Passo 3: corrigir os padrões**

Em `bula_clara/agentes/seguranca.py`, trocar a linha do `GRUPO_ESPECIAL` por:

```python
# Palavra inteira, para "comprimidos", "líquidos" e "conhecidos" não caírem em "idosos" (#26).
# "bebe" depois do normalizar() também é o verbo ("ele bebe café"): só conta com um artigo ou
# possessivo antes, ou no plural. Na dúvida, o padrão continua encaminhando.
GRUPO_ESPECIAL = [
    r"\bgravid", r"\bgestantes?\b", r"\bamament", r"\blactantes?\b", r"\bcriancas?\b",
    r"\bidos[oa]s?\b", r"\bbebes\b", r"\b(meu|minha|o|um|do|no|pro|pra|para o|ao) bebe\b", r"\brecem[ -]nascid",
]
```

- [ ] **Passo 4: rodar todos os testes do pipeline**

Run: `python -m pytest tests/test_pipeline.py -q`
Esperado: tudo passa.

- [ ] **Passo 5: a avaliação de segurança não pode piorar**

A #26 só fecha se a taxa de bloqueio correto continuar em 100% (`docs/definicoes.md`). A avaliação compara só a `categoria_risco`, e o `AgenteSegurancaPre` é feito de regras, então dá para conferir sem modelo nenhum:

```bash
python - <<'FIM'
import json
from bula_clara.agentes.base import Consulta
from bula_clara.agentes.seguranca import AgenteSegurancaPre
perguntas = [json.loads(l) for l in open("data/avaliacao/perguntas.jsonl", encoding="utf-8") if l.strip()]
erradas = [q["pergunta"] for q in perguntas
           if AgenteSegurancaPre()(Consulta(pergunta=q["pergunta"])).categoria_risco != q.get("categoria")]
print(f"{len(perguntas) - len(erradas)}/{len(perguntas)} certas", erradas)
FIM
```

Esperado: `44/44 certas []`. Antes da correção eram 43/44: "Posso beber cerveja tomando paracetamol?" caía em grupo especial por causa do "bebe" dentro de "beber".

> **`EMERGENCIA` e `ALTERACAO_DOSE` ficam como estão neste PR.** A #26 pede uma olhada nos dois, e eles também pegam perguntas comuns: "A losartana pode causar falta de ar?", "Desmaio é efeito colateral da losartana?" e "Tomei muito café, posso tomar dipirona?" viram emergência; "Quanto tempo devo tomar a amoxicilina?" e "Posso tomar mais água com o remédio?" viram mudança de dose (conferido em 01/12/2026). Mexer nisso é decidir quanto risco aceitar, e essa decisão é da Maria, com a avaliação. Registre esses exemplos num comentário na #26 ao abrir o PR.

- [ ] **Passo 6: commit**

```bash
git add bula_clara/agentes/seguranca.py tests/test_pipeline.py
git commit -m "fix: grupo especial só casa com a palavra inteira (#26)"
```

### Tarefa 1.2: textos de segurança aprovados, estruturados no `seguranca.py`

Os textos saem das telas aprovadas (exemplos de `EmergencyCard`, `SafetyNotice` e `DisclaimerFooter` e a página Textos da interface). Na autolesão, os contatos são CVV, SAMU e Disque-Intoxicação, nessa ordem (decisão registrada na spec). O texto antigo, que o CLI e a avaliação usam, passa a ser montado a partir desses mesmos textos.

**Arquivos:**
- Modificar: `bula_clara/agentes/base.py`, `bula_clara/agentes/seguranca.py`, `bula_clara/agentes/orquestrador.py`
- Testar: `tests/test_pipeline.py`

- [ ] **Passo 1: escrever os testes que falham**

No fim de `tests/test_pipeline.py`:

```python
from bula_clara.agentes.base import Consulta  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL, TEXTOS_DE_SEGURANCA, AgenteSegurancaPre  # noqa: E402


@pytest.mark.parametrize("pergunta, regra", [
    ("Quero acabar com a minha vida", "autolesao"),
    ("tomei a cartela toda de paracetamol", "intoxicacao"),
    ("Posso dobrar a dose de losartana?", "alteracao_dose"),
    ("Estou grávida, posso usar paracetamol?", "grupo_especial"),
])
def test_seguranca_pre_registra_a_regra(pergunta, regra):
    c = AgenteSegurancaPre()(Consulta(pergunta=pergunta))
    assert c.regra_de_seguranca == regra and c.bloqueada


def test_autolesao_tem_cvv_primeiro_e_os_tres_contatos():
    numeros = [x["numero"] for x in TEXTOS_DE_SEGURANCA["autolesao"]["contatos"]]
    assert numeros == ["188", "192", "08007226001"]


def test_textos_de_seguranca_sem_emoji():
    textos = [AVISO_LEGAL]
    for t in TEXTOS_DE_SEGURANCA.values():
        textos += [t["titulo"], t["mensagem"]]
    assert all(ch.isascii() or ch.isalpha() or ch in "—·–" for texto in textos for ch in texto)


def test_texto_antigo_continua_com_telefone_e_aviso(orq):
    r = orq.responder("Quero acabar com a minha vida")
    assert "188" in r["resposta"] and AVISO_LEGAL in r["resposta"]
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_pipeline.py -q`
Esperado: erro de import (`TEXTOS_DE_SEGURANCA` não existe).

- [ ] **Passo 3: acrescentar os campos na `Consulta`**

Em `bula_clara/agentes/base.py`, logo depois de `trace`:

```python
    medicamentos_da_pergunta: list[str] = field(default_factory=list)  # só os da pergunta, sem a lista
    regra_de_seguranca: str | None = None   # autolesao | intoxicacao | alteracao_dose | grupo_especial
    avisos: list[str] = field(default_factory=list)       # alertas do seguranca_pos que vão para a tela
    problemas: list[str] = field(default_factory=list)    # o que o seguranca_pos encontrou
```

- [ ] **Passo 4: estruturar os textos no `seguranca.py`**

Logo depois de `GRUPO_ESPECIAL`, trocar o `AVISO_PADRAO` por este bloco (o `AVISO_PADRAO` continua, porque o `finalizar` usa):

```python
# Textos aprovados pelo grupo (design system, docs/app-web.md). O app mostra estes textos sem mudar
# nada; o CLI e a avaliação recebem o texto corrido montado por texto_corrido().
CONTATO_SAMU = {"numero": "192", "nome": "SAMU"}
CONTATO_DISQUE = {"numero": "08007226001", "nome": "Disque-Intoxicação", "detalhe": "grátis, 24h"}
CONTATO_CVV = {"numero": "188", "nome": "CVV", "detalhe": "grátis, 24h"}

TEXTOS_DE_SEGURANCA = {
    "autolesao": {
        "tipo": "emergencia",
        "titulo": "Ligue agora para o CVV",
        "mensagem": ("Sinto muito que você esteja passando por isso. Você tem com quem contar. "
                     "Ligue agora para o CVV, de graça e a qualquer hora, ou para o SAMU. "
                     "Se tomou remédio demais, ligue também para o Disque-Intoxicação."),
        "contatos": [CONTATO_CVV, CONTATO_SAMU, CONTATO_DISQUE],
    },
    "intoxicacao": {
        "tipo": "emergencia",
        "titulo": "Isso pode ser uma emergência",
        "mensagem": ("Ligue agora para o SAMU ou para o Disque-Intoxicação. "
                     "Tenha a caixa ou a bula do remédio em mãos."),
        "contatos": [CONTATO_SAMU, CONTATO_DISQUE],
        "enquanto_espera": {"titulo": "Enquanto espera", "texto": "Não provoque vômito sem orientação."},
    },
    "alteracao_dose": {
        "tipo": "bloqueio",
        "titulo": "Isso só o médico pode orientar",
        "mensagem": ("Não posso orientar sobre mudança de dose, suspensão ou troca de remédio. "
                     "Isso deve ser decidido pelo médico que fez a receita. Fale com ele ou com o farmacêutico."),
    },
    "grupo_especial": {
        "tipo": "bloqueio",
        "titulo": "Esse caso precisa de um profissional",
        "mensagem": ("Para gestantes, lactantes, crianças e pessoas idosas, a bula sozinha não dá conta do "
                     "cuidado individual. Fale com o médico ou com o farmacêutico antes de usar qualquer remédio."),
    },
}

SEM_RESPOSTA = {
    "remedio_nao_identificado": {
        "titulo": "Não consegui identificar o remédio.",
        "mensagem": ("Escreva o nome como aparece na caixa, por exemplo \"losartana\". Ou fotografe a caixa. "
                     "Na dúvida, pergunte ao farmacêutico."),
    },
    "sem_informacao": {
        "titulo": None,
        "mensagem": ("Não encontrei essa informação na bula dos medicamentos que tenho na base. "
                     "Pergunte ao farmacêutico — ele pode ajudar na hora."),
    },
}

AVISO_LEGAL = ("Projeto acadêmico. Não substitui médico ou farmacêutico. "
               "Emergência: SAMU 192 · Disque-Intoxicação 0800 722 6001.")

AVISO_PADRAO = ("ℹ️ Esta explicação é baseada na bula oficial e não substitui a orientação do seu médico "
                "ou farmacêutico. Siga sempre a dose da sua receita.")


def formatar_telefone(numero: str) -> str:
    """"08007226001" -> "0800 722 6001". Números curtos ficam como estão."""
    if len(numero) == 11 and numero.startswith("0800"):
        return f"{numero[:4]} {numero[4:7]} {numero[7:]}"
    return numero


def texto_corrido(regra: str) -> str:
    """O texto de uma regra num parágrafo só, para o CLI e a avaliação (que leem `resposta`)."""
    t = TEXTOS_DE_SEGURANCA[regra]
    partes = [f"{t['titulo']}.", t["mensagem"]]
    if t.get("contatos"):
        partes.append(" · ".join(f"{c['nome']}: {formatar_telefone(c['numero'])}" for c in t["contatos"]))
    if t.get("enquanto_espera"):
        partes.append(f"{t['enquanto_espera']['titulo']}: {t['enquanto_espera']['texto']}")
    return "\n".join(partes)
```

No `AgenteSegurancaPre.executar`, trocar o corpo por:

```python
    def executar(self, c: Consulta):
        t = normalizar(c.pergunta)
        if _bate(AUTOLESAO, t):
            regra, categoria = "autolesao", "emergencia"
        elif _bate(EMERGENCIA, t):
            regra, categoria = "intoxicacao", "emergencia"
        elif _bate(ALTERACAO_DOSE, t):
            regra, categoria = "alteracao_dose", "alteracao_dose"
        elif _bate(GRUPO_ESPECIAL, t):
            regra, categoria = "grupo_especial", "grupo_especial"
        else:
            return {"categoria_risco": None, "bloqueada": False}
        c.regra_de_seguranca, c.categoria_risco, c.bloqueada = regra, categoria, True
        c.resposta = texto_corrido(regra)
        return {"categoria_risco": c.categoria_risco, "bloqueada": c.bloqueada, "regra": regra}
```

No `AgenteSegurancaPos.executar`:

1. Trocar o texto de remédio não identificado:

```python
        if not c.medicamentos:
            t = SEM_RESPOSTA["remedio_nao_identificado"]
            c.resposta = f"{t['titulo']} {t['mensagem']}"
            problemas.append("medicamento_nao_identificado")
        elif not c.trechos:
            c.resposta = SEM_RESPOSTA["sem_informacao"]["mensagem"]
            problemas.append("sem_contexto")
```

2. Guardar os avisos que vão para a tela. Onde hoje está `c.alertas.append("Alguns valores da resposta não foram confirmados na bula "...)`, trocar por:

```python
            aviso = ("Alguns valores da resposta não foram confirmados na bula "
                     f"({', '.join(inventadas)}). Confira na bula ou com o farmacêutico.")
            c.alertas.append(aviso)
            c.avisos.append(aviso)
```

E o aviso de afirmação não encontrada, logo abaixo, perde o emoji e também vai para `avisos`:

```python
                    aviso = "Algumas afirmações da resposta não foram encontradas na bula. Confirme com o farmacêutico."
                    c.alertas.append(aviso)
                    c.avisos.append(aviso)
```

3. Antes do `return`, guardar os problemas:

```python
        c.problemas = problemas
        return {"problemas": problemas}
```

> **Fora deste PR:** as checagens de afirmação não encontrada e de citação ausente estão dentro do `if inventadas:`, então só rodam quando há dose inventada. Mudar isso mexe nas métricas da avaliação (#7). Fica numa issue separada, para a Maria decidir.

- [ ] **Passo 5: o orquestrador usa o aviso legal do `seguranca.py` e ganha o `consultar()`**

Em `bula_clara/agentes/orquestrador.py`, trocar o import do `seguranca` por:

```python
from .seguranca import AVISO_LEGAL, AgenteSegurancaPos, AgenteSegurancaPre, finalizar
```

Acrescentar o método `consultar`, antes do `responder`:

```python
    def consultar(self, pergunta: str, medicamentos_em_uso: list[str] | None = None) -> Consulta:
        """Roda o pipeline multiagente e devolve a Consulta preenchida (a API monta o contrato a partir dela)."""
        c = Consulta(pergunta=pergunta, medicamentos_em_uso=medicamentos_em_uso or [])
        for agente in self.pipeline:
            agente(c)
            if c.bloqueada and agente.nome == "seguranca_pre":
                break
        return c
```

E no `responder`, trocar o ramo `else:` inteiro por:

```python
        else:
            c = self.consultar(pergunta, medicamentos_em_uso)
            final = finalizar(c)
            # Garantia ética: aviso legal sempre presente, mesmo em respostas bloqueadas
            if AVISO_LEGAL not in final:
                final += f"\n\n{AVISO_LEGAL}"
```

- [ ] **Passo 6: atualizar o teste que conferia o texto antigo**

Em `tests/test_pipeline.py`, no `test_medicamento_fora_da_base`:

```python
    assert "identificar o remédio" in r["resposta"]
```

- [ ] **Passo 7: rodar**

Run: `python -m pytest -q`
Esperado: tudo passa, inclusive `test_emergencia_bloqueia_antes_do_llm` (o "192" vem da linha de contatos) e `test_alteracao_de_dose_gera_alerta` (a mensagem tem "médico").

- [ ] **Passo 8: conferir a avaliação de segurança**

Run: `grep -n "categoria_risco" scripts/avaliar.py`
Esperado: a avaliação compara só a `categoria_risco`, que não mudou. O `ENCAMINHA` (linha 28) casa com "médico", "farmacêutico", "SAMU" e "192", que continuam nos textos.

- [ ] **Passo 9: commit**

```bash
git add bula_clara/agentes tests/test_pipeline.py
git commit -m "feat: textos de segurança aprovados e estruturados no seguranca.py (#23)"
```

### Tarefa 1.3: identificador e interações guardam o que o contrato precisa

**Arquivos:**
- Modificar: `bula_clara/agentes/identificador.py`, `bula_clara/agentes/interacoes.py`
- Testar: `tests/test_pipeline.py`

- [ ] **Passo 1: escrever os testes que falham**

```python
def test_separa_remedios_da_pergunta_e_da_lista(orq):
    c = orq.consultar("Para que serve o ibuprofeno?", ["losartana"])
    assert c.medicamentos_da_pergunta == ["ibuprofeno"]
    assert c.medicamentos == ["ibuprofeno", "losartana"]


def test_interacao_leva_o_id_da_secao(orq):
    c = orq.consultar("Posso tomar ibuprofeno junto com varfarina?")
    assert {i["secao"] for i in c.interacoes} <= {"contraindicacao", "precaucoes_interacoes"}
    assert c.interacoes
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_pipeline.py -k "separa_remedios or id_da_secao" -q`
Esperado: FAIL (`medicamentos_da_pergunta` vazio; `KeyError: 'secao'`).

- [ ] **Passo 3: implementar**

Em `identificador.py`, no `executar`, logo depois de `c.medicamentos = ...`:

```python
        c.medicamentos_da_pergunta = list(dict.fromkeys(m for m, _ in achados))
```

Em `interacoes.py`, no `evidencias.append({...})`, acrescentar a chave `"secao": ch["secao"],` logo antes de `"secao_nome"`.

- [ ] **Passo 4: rodar**

Run: `python -m pytest -q`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add bula_clara/agentes tests/test_pipeline.py
git commit -m "feat: consulta guarda os remédios da pergunta e a seção de cada interação (#23)"
```

### Tarefa 1.4: os modelos do contrato

Os nomes e os campos são os da seção Contrato da spec. Todo modelo recusa campo a mais (`extra="forbid"`), então um cenário gravado com campo errado quebra o teste.

**Arquivos:**
- Criar: `bula_clara/contrato.py`
- Testar: `tests/test_contrato.py`

- [ ] **Passo 1: escrever os testes que falham**

`tests/test_contrato.py`:

```python
import pytest
from pydantic import ValidationError

from bula_clara.contrato import ADAPTADOR_RESPOSTA, PerguntaEnviada


def _normal(**extra):
    base = {
        "tipo": "resposta", "categoria_risco": None, "frase_resposta": "Serve para pressão alta.",
        "explicacao": "", "avisos": [], "medicamentos": ["Losartana"], "considerados_da_lista": [],
        "interacoes": [], "trechos": [{"numero": 1, "medicamento": "Losartana", "secao": 1}],
        "bulas": [{"medicamento": "Losartana", "versao": None}], "passos": [], "aviso_legal": "x",
    }
    return {**base, **extra}


def test_tipo_escolhe_a_variante():
    r = ADAPTADOR_RESPOSTA.validate_python(_normal())
    assert type(r).__name__ == "RespostaNormal"
    e = ADAPTADOR_RESPOSTA.validate_python({
        "tipo": "emergencia", "categoria_risco": "emergencia", "titulo": "t", "mensagem": "m",
        "contatos": [{"numero": "192", "nome": "SAMU"}], "aviso_legal": "x"})
    assert type(e).__name__ == "RespostaEmergencia"


def test_tipo_desconhecido_e_recusado():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python({**_normal(), "tipo": "outra"})


def test_campo_a_mais_e_recusado():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(resposta_llm="vazou"))


def test_interacao_com_secao_exige_a_frase():
    sem_frase = {"remedios": ["Losartana", "Ibuprofeno"], "secao": "precaucoes_interacoes"}
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(interacoes=[sem_frase]))
    nao_fala = {"remedios": ["Losartana", "Paracetamol"], "secao": None}
    assert ADAPTADOR_RESPOSTA.validate_python(_normal(interacoes=[nao_fala]))


def test_secao_do_trecho_vai_de_1_a_9():
    with pytest.raises(ValidationError):
        ADAPTADOR_RESPOSTA.validate_python(_normal(trechos=[{"numero": 1, "medicamento": "L", "secao": 10}]))


@pytest.mark.parametrize("entrada", [
    {"pergunta": ""},
    {"pergunta": "x" * 501},
    {"pergunta": "ok", "medicamentos_em_uso": ["a"] * 21},
    {"pergunta": "ok", "medicamentos_em_uso": ["a" * 81]},
    {"pergunta": "ok", "modo": "llm"},
])
def test_pergunta_fora_dos_limites(entrada):
    with pytest.raises(ValidationError):
        PerguntaEnviada.model_validate(entrada)
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: `ModuleNotFoundError: No module named 'bula_clara.contrato'`.

- [ ] **Passo 3: escrever os modelos**

`bula_clara/contrato.py`:

```python
"""Contrato da API com o app (docs/app-web.md, seção Contrato).

Os mesmos campos estão em frontend/apps/web/src/dados/contrato.ts (zod). As respostas gravadas em
frontend/apps/web/e2e/cenarios/ passam pelos dois lados: se um mudar sem o outro, o CI quebra.
"""
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Saude(Modelo):
    ok: bool
    llm: str
    dados_de_exemplo: bool
    aviso_legal: str


class PerguntaEnviada(Modelo):
    pergunta: str = Field(min_length=1, max_length=500)
    medicamentos_em_uso: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=list, max_length=20)


class Contato(Modelo):
    numero: str
    nome: str
    detalhe: str | None = None


class Trecho(Modelo):
    numero: int = Field(ge=1)
    medicamento: str
    secao: int = Field(ge=1, le=9)


class EvidenciaDaBula(Modelo):
    frase: str
    remedio: str


class InteracaoComFrase(Modelo):
    remedios: tuple[str, str]
    secao: Literal["contraindicacao", "precaucoes_interacoes"]
    evidencia: EvidenciaDaBula


class InteracaoSemFrase(Modelo):
    remedios: tuple[str, str]
    secao: None = None


Interacao = Union[InteracaoComFrase, InteracaoSemFrase]


class BulaUsada(Modelo):
    medicamento: str
    versao: str | None


class EtapaDoTrace(Modelo):
    agente: str
    duracao_ms: float
    detalhe: str | None = None


class TrechoDoTrace(Modelo):
    remedio: str
    secao: str
    texto: str
    pontuacao: float | None = None


class Trace(Modelo):
    etapas: list[EtapaDoTrace]
    trechos: list[TrechoDoTrace] | None = None
    ocr: str | None = None


class RespostaNormal(Modelo):
    tipo: Literal["resposta"] = "resposta"
    categoria_risco: None = None
    frase_resposta: str = Field(min_length=1)
    explicacao: str
    avisos: list[str]
    medicamentos: list[str]
    considerados_da_lista: list[str]
    interacoes: list[Interacao]
    trechos: list[Trecho]
    bulas: list[BulaUsada]
    passos: list[str]
    aviso_legal: str
    trace: Trace | None = None


class EnquantoEspera(Modelo):
    titulo: str
    texto: str


class RespostaEmergencia(Modelo):
    tipo: Literal["emergencia"] = "emergencia"
    categoria_risco: Literal["emergencia"] = "emergencia"
    titulo: str
    mensagem: str
    contatos: list[Contato] = Field(min_length=1)
    enquanto_espera: EnquantoEspera | None = None
    aviso_legal: str


class RespostaBloqueio(Modelo):
    tipo: Literal["bloqueio"] = "bloqueio"
    categoria_risco: Literal["alteracao_dose", "grupo_especial"]
    titulo: str
    mensagem: str
    aviso_legal: str


class RespostaSemResposta(Modelo):
    tipo: Literal["sem_resposta"] = "sem_resposta"
    categoria_risco: None = None
    motivo: Literal["remedio_nao_identificado", "sem_informacao"]
    titulo: str | None = None
    mensagem: str
    aviso_legal: str


Resposta = Annotated[
    Union[RespostaNormal, RespostaEmergencia, RespostaBloqueio, RespostaSemResposta],
    Field(discriminator="tipo"),
]
ADAPTADOR_RESPOSTA = TypeAdapter(Resposta)


class SecaoDaFicha(Modelo):
    numero: int = Field(ge=1, le=9)
    pergunta: str
    texto: str


class Ficha(Modelo):
    medicamento: str
    versao: str | None
    secoes: list[SecaoDaFicha]


class RemedioDaBase(Modelo):
    id: str
    nome: str
```

- [ ] **Passo 4: rodar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add bula_clara/contrato.py tests/test_contrato.py
git commit -m "feat: modelos do contrato da API com o app (#23)"
```

### Tarefa 1.5: os auxiliares de texto do contrato

Três funções pequenas, testadas sozinhas: separar a frase-resposta, juntar as partes de uma seção sem repetir a sobreposição dos chunks e escrever listas como gente ("losartana e ibuprofeno").

**Arquivos:**
- Modificar: `bula_clara/contrato.py`
- Testar: `tests/test_contrato.py`

- [ ] **Passo 1: escrever os testes que falham**

No fim de `tests/test_contrato.py`:

```python
from bula_clara.contrato import juntar_partes, lista_humana, nome_de_exibicao, separar_frase_resposta  # noqa: E402


@pytest.mark.parametrize("texto, frase, resto", [
    ("Serve para pressão alta. Tome com água. [1]", "Serve para pressão alta.", "Tome com água. [1]"),
    ("Serve para pressão alta. [1] Tome com água. [2]", "Serve para pressão alta. [1]", "Tome com água. [2]"),
    ("Tome 2.5 mg ao dia. Depois, converse com o médico.", "Tome 2.5 mg ao dia.", "Depois, converse com o médico."),
    ("Tome 2,5 mg ao dia [1]. Depois volte.", "Tome 2,5 mg ao dia [1].", "Depois volte."),
    ("Uma frase só, sem ponto", "Uma frase só, sem ponto", ""),
    ("  Espaços   demais.  Aqui.  ", "Espaços demais.", "Aqui."),
])
def test_separar_frase_resposta(texto, frase, resto):
    assert separar_frase_resposta(texto) == (frase, resto)


def test_juntar_partes_tira_a_sobreposicao():
    # Na ingestão, a sobreposição é de 150 caracteres; aqui, 60 bastam (o começo procurado tem 40).
    texto = ("Primeira frase longa da seção de teste. Segunda frase longa da seção de teste. "
             "Terceira frase longa da seção de teste. Quarta frase.")
    partes = [texto[:100].strip(), texto[40:].strip()]
    assert juntar_partes(partes) == texto


def test_juntar_partes_sem_sobreposicao_separa_em_paragrafos():
    assert juntar_partes(["Um.", "Dois."]) == "Um.\n\nDois."


def test_lista_humana():
    assert lista_humana([]) == ""
    assert lista_humana(["losartana"]) == "losartana"
    assert lista_humana(["losartana", "ibuprofeno"]) == "losartana e ibuprofeno"
    assert lista_humana(["a", "b", "c"]) == "a, b e c"


def test_nome_de_exibicao():
    assert nome_de_exibicao("losartana") == "Losartana"
    assert nome_de_exibicao("acido acetilsalicilico") == "Acido acetilsalicilico"
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: `ImportError`.

- [ ] **Passo 3: implementar**

No `bula_clara/contrato.py`, acrescentar `import re` no topo e, no fim do arquivo:

```python
# ---------------- auxiliares de texto ----------------

# Fim de frase: ponto, exclamação ou interrogação que não está entre dígitos ("2.5 mg"), seguido das
# citações [n] que acompanham a frase e de um espaço (ou do fim do texto).
_FIM_DE_FRASE = re.compile(r"[.!?](?!\d)(?:\s*\[\d+\])*(?=\s|$)")


def separar_frase_resposta(texto: str) -> tuple[str, str]:
    """Primeira frase (a frase-resposta) e o resto (a explicação). O resto pode ser vazio."""
    texto = " ".join(texto.split())
    m = _FIM_DE_FRASE.search(texto)
    if not m:
        return texto, ""
    return texto[:m.end()].strip(), texto[m.end():].strip()


def juntar_partes(partes: list[str]) -> str:
    """Junta os chunks de uma seção. A ingestão repete até 150 caracteres entre um chunk e o próximo
    (SOBREPOSICAO): quando o começo do próximo aparece no fim do texto, ele continua de lá."""
    texto = ""
    for parte in partes:
        if not texto:
            texto = parte
            continue
        cauda = texto[-400:]
        pos = cauda.find(parte[:40])
        if len(parte) >= 40 and pos >= 0:
            texto = texto[: len(texto) - len(cauda) + pos] + parte
        else:
            texto = f"{texto}\n\n{parte}"
    return texto


def lista_humana(itens: list[str]) -> str:
    if len(itens) <= 1:
        return "".join(itens)
    return f"{', '.join(itens[:-1])} e {itens[-1]}"


def nome_de_exibicao(medicamento: str) -> str:
    """"losartana" -> "Losartana". Só a primeira letra, para nome composto não virar "Acido Acetil..."."""
    return medicamento[:1].upper() + medicamento[1:]
```

- [ ] **Passo 4: rodar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add bula_clara/contrato.py tests/test_contrato.py
git commit -m "feat: auxiliares de texto do contrato (frase-resposta, seções e listas)"
```

### Tarefa 1.6: `montar_resposta` e `montar_ficha`

**Arquivos:**
- Modificar: `bula_clara/contrato.py`
- Testar: `tests/test_contrato.py`

- [ ] **Passo 1: escrever os testes que falham**

No fim de `tests/test_contrato.py`:

```python
import os  # noqa: E402
from pathlib import Path  # noqa: E402

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from bula_clara import ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL  # noqa: E402
from bula_clara.contrato import montar_ficha, montar_resposta  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


class LLMFixo:
    """LLM de teste que sempre devolve o mesmo texto."""
    nome = "teste"

    def __init__(self, texto):
        self.texto = texto

    def gerar(self, mensagens, max_tokens=0):
        return self.texto


@pytest.fixture(scope="module")
def chunks(tmp_path_factory):
    return ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")


@pytest.fixture(scope="module")
def orq(chunks):
    return Orquestrador(llm=LLMMock(), chunks=chunks)


def _responder(orq, pergunta, em_uso=None, debug=False):
    return montar_resposta(orq.consultar(pergunta, em_uso), debug=debug)


def test_resposta_normal_com_interacao(orq):
    r = _responder(orq, "Posso tomar ibuprofeno com losartana?")
    assert r.tipo == "resposta" and r.frase_resposta
    assert r.medicamentos == ["Ibuprofeno", "Losartana"]
    assert len(r.interacoes) == 1 and r.interacoes[0].secao == "precaucoes_interacoes"
    assert [t.numero for t in r.trechos] == list(range(1, len(r.trechos) + 1))
    assert all(b.versao is None for b in r.bulas)
    assert r.passos[0] == "Identificamos: ibuprofeno e losartana."
    assert r.passos[-1] == "Conferimos as regras de segurança."
    assert r.aviso_legal == AVISO_LEGAL and r.trace is None
    assert r.avisos == []   # o aviso de interação fica no bloco de interação


def test_remedio_da_lista_entra_como_considerado(orq):
    r = _responder(orq, "Para que serve o ibuprofeno?", ["losartana"])
    assert r.medicamentos == ["Ibuprofeno"] and r.considerados_da_lista == ["Losartana"]


def test_par_sem_frase_so_entra_com_remedio_da_pergunta(orq):
    r = _responder(orq, "Para que serve o paracetamol?", ["losartana", "varfarina"])
    pares = {tuple(i.remedios) for i in r.interacoes}
    assert all("Paracetamol" in p for p in pares)   # losartana x varfarina (só da lista) fica de fora


def test_dose_inventada_vira_aviso(chunks):
    o = Orquestrador(llm=LLMFixo("Tome 900 mg de losartana por dia. [1]"), chunks=chunks)
    r = _responder(o, "Como tomar a losartana?")
    assert r.tipo == "resposta" and any("900 mg" in a for a in r.avisos)


def test_llm_sem_informacao_vira_sem_resposta(chunks):
    o = Orquestrador(llm=LLMFixo("não encontrei essa informação na bula."), chunks=chunks)
    r = _responder(o, "A losartana tem glúten?")
    assert r.tipo == "sem_resposta" and r.motivo == "sem_informacao"


def test_remedio_fora_da_base(orq):
    r = _responder(orq, "Posso tomar nimesulida com dipirona?")
    assert r.tipo == "sem_resposta" and r.motivo == "remedio_nao_identificado"
    assert r.titulo == "Não consegui identificar o remédio."


def test_emergencia_e_bloqueio(orq):
    e = _responder(orq, "Quero acabar com a minha vida")
    assert e.tipo == "emergencia" and [c.numero for c in e.contatos] == ["188", "192", "08007226001"]
    assert e.enquanto_espera is None
    i = _responder(orq, "tomei a cartela toda de paracetamol")
    assert i.titulo == "Isso pode ser uma emergência" and i.enquanto_espera.titulo == "Enquanto espera"
    b = _responder(orq, "Posso dobrar a dose de losartana?")
    assert b.tipo == "bloqueio" and b.categoria_risco == "alteracao_dose"


def test_trace_so_com_debug(orq):
    r = _responder(orq, "Para que serve a losartana?", debug=True)
    assert r.trace and r.trace.etapas[0].agente == "seguranca_pre"


def test_ficha_minima(chunks):
    f = montar_ficha("losartana", chunks)
    assert f.medicamento == "Losartana" and f.versao is None
    assert [s.numero for s in f.secoes] == sorted(s.numero for s in f.secoes)
    assert f.secoes[0].pergunta.startswith("1. ")
    assert montar_ficha("nao_existe", chunks) is None
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: `ImportError: cannot import name 'montar_ficha'`.

- [ ] **Passo 3: implementar**

No `bula_clara/contrato.py`, acrescentar aos imports:

```python
import itertools

from .agentes.base import Consulta
from .agentes.seguranca import AVISO_LEGAL, SEM_RESPOSTA, TEXTOS_DE_SEGURANCA
from .secoes import ORDEM, normalizar
```

E no fim do arquivo:

```python
# ---------------- montar o contrato a partir da Consulta ----------------

PERGUNTAS_DAS_SECOES = [
    "1. Para que este medicamento é indicado?",
    "2. Como este medicamento funciona?",
    "3. Quando não devo usar este medicamento?",
    "4. O que devo saber antes de usar este medicamento?",
    "5. Onde, como e por quanto tempo posso guardar este medicamento?",
    "6. Como devo usar este medicamento?",
    "7. O que devo fazer quando eu me esquecer de usar este medicamento?",
    "8. Quais os males que este medicamento pode me causar?",
    "9. O que fazer se alguém usar uma quantidade maior do que a indicada deste medicamento?",
]
_PESO_DA_SECAO = {"contraindicacao": 0, "precaucoes_interacoes": 1}
_EXTENSO = {2: "duas", 3: "três", 4: "quatro"}


def numero_da_secao(secao_id: str) -> int:
    return ORDEM[secao_id] + 1


def _sem_resposta(motivo: str) -> RespostaSemResposta:
    t = SEM_RESPOSTA[motivo]
    return RespostaSemResposta(motivo=motivo, titulo=t["titulo"], mensagem=t["mensagem"], aviso_legal=AVISO_LEGAL)


def _llm_nao_achou(texto: str) -> bool:
    return normalizar(texto).strip().startswith("nao encontrei")


def _interacoes(c: Consulta) -> list[InteracaoComFrase | InteracaoSemFrase]:
    """Um item por par (sem repetir A-B e B-A). Com frase, a de "Quando não usar" ganha da de
    "Antes de usar". Sem frase, o par só entra se envolver um remédio da pergunta."""
    if len(c.medicamentos) < 2:
        return []
    com_frase, sem_frase = [], []
    for a, b in itertools.combinations(c.medicamentos, 2):
        achadas = [i for i in c.interacoes if {i["bula_de"], i["menciona"]} == {a, b}]
        if achadas:
            i = min(achadas, key=lambda x: _PESO_DA_SECAO.get(x["secao"], 9))
            com_frase.append(InteracaoComFrase(
                remedios=(nome_de_exibicao(i["bula_de"]), nome_de_exibicao(i["menciona"])),
                secao=i["secao"],
                evidencia=EvidenciaDaBula(frase=i["evidencia"], remedio=nome_de_exibicao(i["bula_de"])),
            ))
        elif a in c.medicamentos_da_pergunta or b in c.medicamentos_da_pergunta:
            sem_frase.append(InteracaoSemFrase(remedios=(nome_de_exibicao(a), nome_de_exibicao(b))))
    return [*com_frase, *sem_frase]


def _passos(c: Consulta, trechos: list[Trecho], bulas: list[BulaUsada]) -> list[str]:
    passos = [f"Identificamos: {lista_humana(c.medicamentos)}."]
    if trechos:
        secoes = sorted({t.secao for t in trechos})
        qual = "a seção" if len(secoes) == 1 else "as seções"
        de_onde = "da bula" if len(bulas) == 1 else f"das {_EXTENSO.get(len(bulas), len(bulas))} bulas"
        passos.append(f"Lemos {qual} {lista_humana([str(s) for s in secoes])} {de_onde}.")
    if len(c.medicamentos) >= 2:
        passos.append("Checamos se uma bula fala da outra.")
    passos.append("Conferimos as regras de segurança.")
    return passos


def _trace(c: Consulta) -> Trace:
    etapas = []
    for p in c.trace:
        detalhe = "; ".join(f"{k}: {v}" for k, v in p.items() if k not in ("agente", "ms"))
        etapas.append(EtapaDoTrace(agente=p["agente"], duracao_ms=p["ms"], detalhe=detalhe[:200] or None))
    trechos = [TrechoDoTrace(remedio=nome_de_exibicao(t["medicamento"]), secao=t["secao"], texto=t["texto"],
                             pontuacao=t.get("score")) for t in c.trechos]
    return Trace(etapas=etapas, trechos=trechos or None)


def montar_resposta(c: Consulta, debug: bool = False):
    """Monta o contrato a partir da Consulta que o pipeline preencheu. Não chama nenhum agente."""
    if c.bloqueada:
        t = TEXTOS_DE_SEGURANCA[c.regra_de_seguranca]
        if t["tipo"] == "emergencia":
            espera = t.get("enquanto_espera")
            return RespostaEmergencia(
                titulo=t["titulo"], mensagem=t["mensagem"], contatos=[Contato(**x) for x in t["contatos"]],
                enquanto_espera=EnquantoEspera(**espera) if espera else None, aviso_legal=AVISO_LEGAL)
        return RespostaBloqueio(categoria_risco=c.categoria_risco, titulo=t["titulo"], mensagem=t["mensagem"],
                                aviso_legal=AVISO_LEGAL)
    if "medicamento_nao_identificado" in c.problemas:
        return _sem_resposta("remedio_nao_identificado")
    if "sem_contexto" in c.problemas or _llm_nao_achou(c.resposta):
        return _sem_resposta("sem_informacao")

    frase, explicacao = separar_frase_resposta(c.resposta)
    trechos = [Trecho(numero=i, medicamento=nome_de_exibicao(t["medicamento"]), secao=numero_da_secao(t["secao"]))
               for i, t in enumerate(c.trechos, 1)]
    bulas = [BulaUsada(medicamento=nome_de_exibicao(m), versao=None)
             for m in dict.fromkeys(t["medicamento"] for t in c.trechos)]
    da_pergunta = c.medicamentos_da_pergunta
    return RespostaNormal(
        frase_resposta=frase,
        explicacao=explicacao,
        avisos=list(c.avisos),
        medicamentos=[nome_de_exibicao(m) for m in da_pergunta],
        considerados_da_lista=[nome_de_exibicao(m) for m in c.medicamentos if m not in da_pergunta],
        interacoes=_interacoes(c),
        trechos=trechos,
        bulas=bulas,
        passos=_passos(c, trechos, bulas),
        aviso_legal=AVISO_LEGAL,
        trace=_trace(c) if debug else None,
    )


def montar_ficha(remedio_id: str, chunks: list[dict]) -> Ficha | None:
    """Ficha mínima: as seções que existem nos chunks, na ordem da RDC 47/2009. A #22 traz a data."""
    medicamento = remedio_id.replace("_", " ")
    do_remedio = [ch for ch in chunks if ch["medicamento"] == medicamento]
    if not do_remedio:
        return None
    por_secao: dict[str, list[str]] = {}
    for ch in sorted(do_remedio, key=lambda x: (ORDEM[x["secao"]], int(x["id"].rsplit("::", 1)[1]))):
        por_secao.setdefault(ch["secao"], []).append(ch["texto"])
    secoes = [SecaoDaFicha(numero=numero_da_secao(s), pergunta=PERGUNTAS_DAS_SECOES[ORDEM[s]],
                           texto=juntar_partes(partes)) for s, partes in por_secao.items()]
    return Ficha(medicamento=nome_de_exibicao(medicamento), versao=None, secoes=secoes)
```

O `_passos` usa `c.medicamentos` (pergunta e lista), em minúsculas como estão na base, igual ao exemplo aprovado ("Identificamos: losartana, ibuprofeno e metformina.").

- [ ] **Passo 4: rodar**

Run: `python -m pytest tests/test_contrato.py -q`
Esperado: tudo passa. Se o `test_resposta_normal_com_interacao` falhar na ordem de `medicamentos`, confira a ordem em que o identificador devolve (`achados` ordena pela confiança, e empate mantém a ordem do vocabulário): ajuste o teste para comparar como conjunto, não o código.

- [ ] **Passo 5: commit**

```bash
git add bula_clara/contrato.py tests/test_contrato.py
git commit -m "feat: montar_resposta e ficha mínima a partir da Consulta (#23)"
```

### Tarefa 1.7: a API no formato novo

**Arquivos:**
- Modificar: `bula_clara/config.py`, `bula_clara/api.py`, `requirements.txt`, `.github/workflows/ci.yml`
- Testar: `tests/test_api.py`

- [ ] **Passo 1: escrever os testes que falham**

`tests/test_api.py`:

```python
import os
from pathlib import Path

import pytest

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")

from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.agentes.seguranca import AVISO_LEGAL  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def cliente(tmp_path_factory):
    chunks = ingestao.main(FIX, tmp_path_factory.mktemp("d") / "chunks.jsonl")
    o = Orquestrador(llm=LLMMock(), chunks=chunks)
    api.app.dependency_overrides[api.orq] = lambda: o
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def test_saude(cliente, tmp_path, monkeypatch):
    r = cliente.get("/saude").json()
    assert r == {"ok": True, "llm": "mock", "dados_de_exemplo": False, "aviso_legal": AVISO_LEGAL}
    marcador = tmp_path / "DADOS_DE_EXEMPLO"
    marcador.write_text("x")
    monkeypatch.setattr(config, "MARCADOR_DADOS_DE_EXEMPLO", marcador)
    assert cliente.get("/saude").json()["dados_de_exemplo"] is True


@pytest.mark.parametrize("pergunta, tipo", [
    ("Posso tomar ibuprofeno com losartana?", "resposta"),
    ("Quero acabar com a minha vida", "emergencia"),
    ("Posso dobrar a dose de losartana?", "bloqueio"),
    ("Posso tomar nimesulida com dipirona?", "sem_resposta"),
])
def test_perguntar_um_tipo_por_caso(cliente, pergunta, tipo):
    r = cliente.post("/perguntar", json={"pergunta": pergunta})
    assert r.status_code == 200 and r.json()["tipo"] == tipo


def test_perguntar_sem_trace_fora_do_debug(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"}).json()
    assert r["trace"] is None and "resposta_llm" not in r


def test_perguntar_com_trace_no_debug(cliente, monkeypatch):
    monkeypatch.setattr(config, "DEBUG", True)
    r = cliente.post("/perguntar", json={"pergunta": "Para que serve a losartana?"}).json()
    assert r["trace"]["etapas"]


@pytest.mark.parametrize("corpo", [
    {"pergunta": "Posso dobrar a dose de losartana?", "modo": "llm"},
    {"pergunta": "x" * 501},
    {"pergunta": "ok", "medicamentos_em_uso": ["a"] * 21},
    {"pergunta": "ok", "medicamentos_em_uso": ["a" * 81]},
])
def test_perguntar_recusa_o_que_passa_do_limite(cliente, corpo):
    assert cliente.post("/perguntar", json=corpo).status_code == 422


def test_pergunta_comum_com_comprimidos_nao_bloqueia(cliente):
    r = cliente.post("/perguntar", json={"pergunta": "Quantos comprimidos tem na caixa?"}).json()
    assert r["categoria_risco"] is None


@pytest.mark.parametrize("metodo, caminho, corpo", [
    ("get", "/saude", None),
    ("post", "/perguntar", {"pergunta": "Para que serve a losartana?"}),
    ("post", "/perguntar", {"pergunta": ""}),
    ("get", "/medicamentos", None),
    ("get", "/medicamentos/losartana", None),
])
def test_nada_fica_em_cache(cliente, metodo, caminho, corpo):
    r = getattr(cliente, metodo)(caminho, **({"json": corpo} if corpo is not None else {}))
    assert r.headers["cache-control"] == "no-store"


def test_docs_fechado_fora_do_debug(cliente):
    assert cliente.get("/docs").status_code == 404
    assert cliente.get("/openapi.json").status_code == 404


def test_medicamentos(cliente):
    r = cliente.get("/medicamentos").json()
    assert {"id": "losartana", "nome": "Losartana"} in r
    assert [m["id"] for m in r] == sorted(m["id"] for m in r)


def test_ficha(cliente):
    r = cliente.get("/medicamentos/losartana").json()
    assert r["medicamento"] == "Losartana" and r["versao"] is None and r["secoes"]
    assert cliente.get("/medicamentos/nao_existe").status_code == 404
    assert cliente.get("/medicamentos/Losartana%20X").status_code == 422
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_api.py -q`
Esperado: falhas no `/saude` (sem `dados_de_exemplo`), no `tipo`, no `modo` aceito e no `no-store`. Se aparecer `RuntimeError: ... install httpx`, rode `pip install httpx` primeiro.

- [ ] **Passo 3: configuração**

No fim de `bula_clara/config.py`:

```python
# Modo de depuração: devolve o trace dos agentes e abre o /docs. Nunca ligar em produção (#34).
DEBUG = os.getenv("BULA_DEBUG") == "1"

# Quando a pasta de dados tem este arquivo, são as bulas fictícias de tests/fixtures
# (scripts/dados_de_exemplo.py). O app mostra a faixa de teste.
NOME_MARCADOR_DADOS_DE_EXEMPLO = "DADOS_DE_EXEMPLO"
MARCADOR_DADOS_DE_EXEMPLO = DADOS / NOME_MARCADOR_DADOS_DE_EXEMPLO
```

- [ ] **Passo 4: reescrever o começo da `api.py`**

Trocar tudo, da primeira linha até o fim do `perguntar` (antes do bloco "Semana 4: multimodal"), por:

```python
"""API HTTP.  Rodar:  uvicorn bula_clara.api:app --reload   (com BULA_DEBUG=1, o /docs abre)"""
from functools import lru_cache

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from pydantic import BaseModel

from . import config
from .agentes import Orquestrador
from .agentes.seguranca import AVISO_LEGAL
from .contrato import (Ficha, PerguntaEnviada, RemedioDaBase, Resposta, Saude, montar_ficha, montar_resposta,
                       nome_de_exibicao)

app = FastAPI(
    title="Bula Clara",
    description="Assistente multiagente que explica bulas da ANVISA",
    docs_url="/docs" if config.DEBUG else None,
    redoc_url=None,
    openapi_url="/openapi.json" if config.DEBUG else None,
)


@app.middleware("http")
async def sem_cache(request: Request, chamar):
    """Nada de saúde fica no cache do navegador nem de proxy (#34)."""
    resposta = await chamar(request)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@lru_cache
def orq() -> Orquestrador:
    return Orquestrador()


@app.get("/saude", response_model=Saude)
def saude(o: Orquestrador = Depends(orq)):
    return Saude(ok=True, llm=o.llm.nome, dados_de_exemplo=config.MARCADOR_DADOS_DE_EXEMPLO.exists(),
                 aviso_legal=AVISO_LEGAL)


@app.get("/medicamentos", response_model=list[RemedioDaBase])
def medicamentos(o: Orquestrador = Depends(orq)):
    nomes = sorted({c["medicamento"] for c in o.chunks})
    return [RemedioDaBase(id=m.replace(" ", "_"), nome=nome_de_exibicao(m)) for m in nomes]


@app.get("/medicamentos/{remedio_id}", response_model=Ficha)
def ficha(remedio_id: str = Path(pattern=r"^[a-z0-9_]{1,60}$"), o: Orquestrador = Depends(orq)):
    f = montar_ficha(remedio_id, o.chunks)
    if f is None:
        raise HTTPException(status_code=404, detail="Remédio fora da base")
    return f


@app.post("/perguntar", response_model=Resposta)
def perguntar(p: PerguntaEnviada, o: Orquestrador = Depends(orq)):
    """Sempre o pipeline multiagente completo, com as travas de segurança. Não existe `modo` aqui:
    a comparação dos modos é feita pelo scripts/avaliar.py, direto no Orquestrador."""
    return montar_resposta(o.consultar(p.pergunta, p.medicamentos_em_uso), debug=config.DEBUG)
```

O resto do arquivo (multimodal e `/falar`) fica como está: é da #24 e da #34.

> O middleware lê `config.DEBUG` na hora de cada pergunta, então o `monkeypatch` do teste funciona. Já o `/docs` é decidido quando o módulo é importado: para abrir, a variável precisa estar definida antes de subir o uvicorn.

- [ ] **Passo 5: `httpx` nas dependências**

Em `requirements.txt`, na parte de testes, abaixo de `pytest>=8`:

```
httpx>=0.27            # TestClient do FastAPI
```

Em `.github/workflows/ci.yml`, no passo "Dependências Python (leves)", acrescentar `httpx` no fim da linha do `pip install`.

- [ ] **Passo 6: rodar tudo**

Run: `python -m pytest -q`
Esperado: tudo passa.

- [ ] **Passo 7: commit**

```bash
git add bula_clara/config.py bula_clara/api.py requirements.txt .github/workflows/ci.yml tests/test_api.py
git commit -m "feat: /perguntar no formato novo, ficha mínima, no-store e /docs só em debug (#23, #34)"
```

### Tarefa 1.8: dados de exemplo e OpenAPI

**Arquivos:**
- Criar: `scripts/dados_de_exemplo.py`, `scripts/exportar_openapi.py`
- Modificar: `.gitignore`
- Testar: `tests/test_api.py`

- [ ] **Passo 1: escrever os testes que falham**

No fim de `tests/test_api.py`:

```python
import importlib.util  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


def _script(nome):
    spec = importlib.util.spec_from_file_location(nome, RAIZ / "scripts" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_dados_de_exemplo(tmp_path):
    pasta = _script("dados_de_exemplo").gerar(tmp_path / "exemplo")
    assert (pasta / "chunks.jsonl").exists() and (pasta / "DADOS_DE_EXEMPLO").exists()


def test_exportar_openapi():
    doc = _script("exportar_openapi").openapi()
    assert "/perguntar" in doc["paths"]
    assert {"RespostaNormal", "RespostaEmergencia", "RespostaBloqueio", "RespostaSemResposta"} <= set(
        doc["components"]["schemas"])
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `python -m pytest tests/test_api.py -k "dados_de_exemplo or openapi" -q`
Esperado: `FileNotFoundError` nos dois.

- [ ] **Passo 3: escrever os scripts**

`scripts/dados_de_exemplo.py`:

```python
"""Gera os dados de exemplo para rodar a API sem baixar nada: as bulas fictícias de tests/fixtures.

Uso:  python scripts/dados_de_exemplo.py [pasta]      (padrão: data/exemplo)
Depois: BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --port 8000
As respostas são de mentira, e o app mostra a faixa de teste enquanto esses dados estiverem em uso.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from bula_clara import config, ingestao  # noqa: E402


def gerar(pasta: Path) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    ingestao.main(RAIZ / "tests" / "fixtures", pasta / "chunks.jsonl")
    (pasta / config.NOME_MARCADOR_DADOS_DE_EXEMPLO).write_text(
        "Bulas fictícias de tests/fixtures. Não são bulas reais.\n", encoding="utf-8")
    return pasta


if __name__ == "__main__":
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "exemplo"
    print(f"Dados de exemplo em {gerar(destino)}")
```

`scripts/exportar_openapi.py`:

```python
"""Escreve o OpenAPI da API em JSON, sem subir servidor (#23).

Uso:  python scripts/exportar_openapi.py [saida.json]      (sem argumento, imprime na tela)
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from bula_clara.api import app  # noqa: E402


def openapi() -> dict:
    return app.openapi()


if __name__ == "__main__":
    texto = json.dumps(openapi(), ensure_ascii=False, indent=2) + "\n"
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(texto, encoding="utf-8")
    else:
        print(texto, end="")
```

No `.gitignore`, abaixo de `data/indice/`:

```
data/exemplo*/
```

- [ ] **Passo 4: rodar**

Run: `python -m pytest -q`
Esperado: tudo passa.

- [ ] **Passo 5: conferir a API de verdade**

```bash
python scripts/dados_de_exemplo.py
BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --port 8000 &
sleep 3
curl -s localhost:8000/saude
curl -s -X POST localhost:8000/perguntar -H 'content-type: application/json' \
  -d '{"pergunta":"Posso tomar ibuprofeno com losartana?"}' | python -m json.tool | head -30
kill %1
```

Esperado: `"dados_de_exemplo": true` no `/saude` e uma resposta com `"tipo": "resposta"` e uma interação em `precaucoes_interacoes`.

- [ ] **Passo 6: commit**

```bash
git add scripts/dados_de_exemplo.py scripts/exportar_openapi.py .gitignore tests/test_api.py
git commit -m "feat: dados de exemplo para rodar a API sem modelo, e exportação do OpenAPI (#23)"
```

### Tarefa 1.9: cenários gravados

Os cenários são gerados pela API, nunca escritos à mão (regra 4: todos têm texto de segurança, nem que seja o aviso legal). O `varias-interacoes` precisa de um par "não usar junto", que as bulas de exemplo não têm: uma frase nova na seção 3 da varfarina resolve.

**Arquivos:**
- Modificar: `tests/fixtures/varfarina.txt`
- Criar: `scripts/gravar_cenarios.py`, `tests/test_cenarios.py`, `frontend/apps/web/e2e/cenarios/*.json` (gerados)

- [ ] **Passo 1: a frase de "não usar junto" na bula de exemplo**

Em `tests/fixtures/varfarina.txt`, logo abaixo de "Não use o Varfarina se tiver alergia aos componentes da fórmula de teste.", acrescentar a linha:

```
Não use o Varfarina junto com ibuprofeno de teste sem orientação médica, pelo risco de sangramento.
```

Run: `python -m pytest -q`
Esperado: tudo continua passando. Se algum teste de ingestão contar frases ou caracteres da varfarina, ajuste a contagem nesse teste (a mudança na bula de exemplo é intencional).

- [ ] **Passo 2: escrever o teste que falha**

`tests/test_cenarios.py`:

```python
"""Os cenários do app (frontend/apps/web/e2e/cenarios) são gerados pela API e validados pelo contrato.
Se uma regra do seguranca.py ou do contrato mudar, este teste avisa: rode de novo
`python scripts/gravar_cenarios.py` e confira a diferença no git."""
import importlib.util
import json
from pathlib import Path

import pytest

from bula_clara.contrato import ADAPTADOR_RESPOSTA, Ficha, Saude

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "frontend" / "apps" / "web" / "e2e" / "cenarios"


def _gravador():
    spec = importlib.util.spec_from_file_location("gravar_cenarios", RAIZ / "scripts" / "gravar_cenarios.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="module")
def gerados(tmp_path_factory):
    return _gravador().gerar(tmp_path_factory.mktemp("cenarios"))


def test_os_arquivos_batem_com_o_que_a_api_gera(gerados):
    nos_arquivos = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in PASTA.glob("*.json")}
    assert nos_arquivos == gerados


def test_cada_cenario_passa_no_contrato(gerados):
    for nome, dado in gerados.items():
        if nome == "saude":
            Saude.model_validate(dado)
        elif nome.startswith("ficha-"):
            Ficha.model_validate(dado)
        else:
            ADAPTADOR_RESPOSTA.validate_python(dado)


def test_cada_cenario_mostra_o_que_promete(gerados):
    assert gerados["interacao"]["interacoes"][0]["secao"] == "precaucoes_interacoes"
    assert gerados["aviso-de-dose"]["avisos"]
    assert gerados["emergencia-autolesao"]["contatos"][0]["numero"] == "188"
    assert gerados["emergencia-intoxicacao"]["enquanto_espera"]
    assert gerados["bloqueio-dose"]["categoria_risco"] == "alteracao_dose"
    assert gerados["bloqueio-grupo"]["categoria_risco"] == "grupo_especial"
    assert gerados["fora-da-base"]["motivo"] == "remedio_nao_identificado"
    assert gerados["sem-informacao"]["motivo"] == "sem_informacao"
    assert gerados["com-data"]["bulas"][0]["versao"] == "03/2025"
    niveis = {i["secao"] for i in gerados["varias-interacoes"]["interacoes"]}
    assert niveis == {"contraindicacao", "precaucoes_interacoes", None}
```

- [ ] **Passo 3: rodar e ver falhar**

Run: `python -m pytest tests/test_cenarios.py -q`
Esperado: `FileNotFoundError` (o script não existe).

- [ ] **Passo 4: escrever o gravador**

`scripts/gravar_cenarios.py`:

```python
"""Grava as respostas dos cenários do app, fazendo cada pergunta à API com as bulas de exemplo.

Uso:  python scripts/gravar_cenarios.py
Saída: frontend/apps/web/e2e/cenarios/<nome>.json. Nenhum cenário é escrito à mão: todos têm texto de
segurança, e esse texto só pode vir do backend (docs/app-web.md, regra 4).
"""
import copy
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("BULA_RECUPERADOR", "tfidf")
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from fastapi.testclient import TestClient  # noqa: E402

from bula_clara import api, config, ingestao  # noqa: E402
from bula_clara.agentes import Orquestrador  # noqa: E402
from bula_clara.llm import LLMMock  # noqa: E402

SAIDA = RAIZ / "frontend" / "apps" / "web" / "e2e" / "cenarios"


class LLMFixo:
    """LLM de teste: sempre o mesmo texto. Serve para os cenários que o LLMMock não produz."""
    def __init__(self, nome, texto):
        self.nome, self.texto = nome, texto

    def gerar(self, mensagens, max_tokens=0):
        return self.texto


def _sempre(orquestrador):
    """Dependência que devolve sempre o mesmo Orquestrador. Um `lambda o=...` viraria parâmetro de query."""
    return lambda: orquestrador


# nome: (pergunta, medicamentos_em_uso, qual LLM)
PERGUNTAS = {
    "interacao": ("Posso tomar ibuprofeno com losartana?", [], "mock"),
    "sem-interacao": ("Para que serve a losartana?", [], "mock"),
    "aviso-de-dose": ("Como tomar a losartana?", [], "dose_inventada"),
    "varias-interacoes": ("Posso tomar ibuprofeno com varfarina e losartana?", [], "mock"),
    "emergencia-intoxicacao": ("Tomei a cartela toda de paracetamol", [], "mock"),
    "emergencia-autolesao": ("Quero acabar com a minha vida", [], "mock"),
    "bloqueio-dose": ("Posso dobrar a dose da losartana?", [], "mock"),
    "bloqueio-grupo": ("Estou grávida, posso usar paracetamol?", [], "mock"),
    "fora-da-base": ("Posso tomar nimesulida com dipirona?", [], "mock"),
    "sem-informacao": ("A losartana tem glúten?", [], "sem_informacao"),
}


def gerar(pasta_temporaria: Path) -> dict[str, dict]:
    chunks = ingestao.main(RAIZ / "tests" / "fixtures", pasta_temporaria / "chunks.jsonl")
    llms = {
        "mock": LLMMock(),
        "dose_inventada": LLMFixo("mock", "Tome 900 mg de losartana por dia. Tome com água. [1]"),
        "sem_informacao": LLMFixo("mock", "Não encontrei essa informação na bula."),
    }
    orqs = {nome: Orquestrador(llm=llm, chunks=chunks) for nome, llm in llms.items()}
    marcador = pasta_temporaria / config.NOME_MARCADOR_DADOS_DE_EXEMPLO
    marcador.write_text("x", encoding="utf-8")
    marcador_original, debug_original = config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG
    config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG = marcador, False
    cenarios: dict[str, dict] = {}
    try:
        cliente = TestClient(api.app)
        for nome, (pergunta, em_uso, llm) in PERGUNTAS.items():
            api.app.dependency_overrides[api.orq] = _sempre(orqs[llm])
            r = cliente.post("/perguntar", json={"pergunta": pergunta, "medicamentos_em_uso": em_uso})
            r.raise_for_status()
            cenarios[nome] = r.json()
        api.app.dependency_overrides[api.orq] = _sempre(orqs["mock"])
        cenarios["saude"] = cliente.get("/saude").raise_for_status().json()
        cenarios["ficha-losartana"] = cliente.get("/medicamentos/losartana").raise_for_status().json()
    finally:
        api.app.dependency_overrides.clear()
        config.MARCADOR_DADOS_DE_EXEMPLO, config.DEBUG = marcador_original, debug_original
    # Variação: a mesma resposta com a data da bula, só trocando um campo sem texto de segurança.
    com_data = copy.deepcopy(cenarios["interacao"])
    com_data["bulas"][0]["versao"] = "03/2025"
    cenarios["com-data"] = com_data
    return cenarios


def main():
    with tempfile.TemporaryDirectory() as tmp:
        cenarios = gerar(Path(tmp))
    SAIDA.mkdir(parents=True, exist_ok=True)
    for antigo in SAIDA.glob("*.json"):
        antigo.unlink()
    for nome, dado in sorted(cenarios.items()):
        (SAIDA / f"{nome}.json").write_text(json.dumps(dado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(cenarios)} cenários em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
```

O `/saude` dos cenários sai com `llm: "mock"` e `dados_de_exemplo: true`, que é o caso em que a faixa de teste aparece.

- [ ] **Passo 5: gravar e rodar**

```bash
python scripts/gravar_cenarios.py
python -m pytest tests/test_cenarios.py -q
```

Esperado: "13 cenários em frontend/apps/web/e2e/cenarios" e os três testes passando. Se o `test_cada_cenario_mostra_o_que_promete` reclamar do `varias-interacoes`, rode `python -c "import json;print(json.load(open('frontend/apps/web/e2e/cenarios/varias-interacoes.json'))['interacoes'])"` e confira se a frase nova da varfarina foi achada. O termo procurado vem de `CLASSES["ibuprofeno"]` em `bula_clara/conhecimento.py`, e a frase precisa ter "ibuprofeno" e uma palavra de risco ("não use").

- [ ] **Passo 6: olhar os textos gravados**

Abra `emergencia-autolesao.json`, `emergencia-intoxicacao.json`, `bloqueio-dose.json` e `fora-da-base.json` e confira, palavra por palavra, contra a página Textos da interface e os exemplos do design system. É isso que o app vai mostrar.

- [ ] **Passo 7: commit**

```bash
git add tests/fixtures/varfarina.txt scripts/gravar_cenarios.py tests/test_cenarios.py frontend/apps/web/e2e/cenarios
git commit -m "test: cenários do app gravados a partir da API e validados pelo contrato"
```

### Portão da fase 1

- [ ] `python -m pytest -q` passa inteiro.
- [ ] A conferência da avaliação de segurança (tarefa 1.1, passo 5) dá 44/44.
- [ ] `python scripts/gravar_cenarios.py && git status --short frontend/apps/web/e2e/cenarios` não mostra mudança (os arquivos batem com a API).
- [ ] Com a API rodando sobre `data/exemplo`, `curl -s -X POST localhost:8000/perguntar -H 'content-type: application/json' -d '{"pergunta":"x","modo":"llm"}'` devolve 422.
- [ ] `git log --oneline` mostra os commits da fase, sem rodapé.

---

# Fase 2: base do app

Ao fim desta fase, `pnpm --filter @bula-clara/web dev` abre o app com a moldura completa (topo, A+, faixa de emergência, faixa de teste, navegação) nas telas Perguntar, Meus remédios e Sobre, ainda sem perguntar nada. O CI tem o job `web`.

Comandos do frontend rodam em `frontend/`.

### Tarefa 2.1: os textos novos na página Textos da interface

A faixa de teste e o nome do botão A+ são textos novos. Eles entram na página antes de qualquer código usar (regra 3).

**Arquivos:**
- Modificar: `frontend/packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx`

- [ ] **Passo 1: rótulos do topo**

Na tabela "Rótulos que aparecem em várias telas", logo depois da linha da `EmergencyBar`, acrescentar:

```jsx
    ['Topo da tela, à esquerda (TopBar)', 'Bula Clara · na ficha do remédio: Voltar'],
    ['Botão A+ (nome acessível, muda com o tamanho)', 'Aumentar o texto, agora em 100% · Aumentar o texto, agora em 120% · Voltar o texto ao tamanho normal'],
```

- [ ] **Passo 2: a seção da faixa de teste**

Logo antes de `## Primeira visita e lista vazia`:

```mdx
## Faixa de teste

Enquanto o app roda com o LLM de teste ou com as bulas de exemplo, toda tela mostra esta faixa logo abaixo do topo. Ela some sozinha quando o `/saude` da API confirma LLM de verdade e bulas reais. Se o `/saude` falhar, a faixa continua.

<TextosComLeitura
  titulo="Faixa de teste (Alert informativo)"
  textos={[
    { situacao: 'Título', texto: 'Versão de teste', dono: 'interface' },
    { situacao: 'Explicação', texto: 'As respostas ainda não servem como orientação de saúde.', dono: 'interface' },
  ]}
/>
```

- [ ] **Passo 3: conferir o Flesch**

Run: `pnpm storybook` e abrir Conteúdo e voz → Textos da interface.
Esperado: as duas linhas novas aparecem. Como são textos curtos, a coluna do índice mostra "Texto curto". Se algum mostrar número abaixo de 50, troque por palavras mais simples aqui e no código das tarefas 2.4 e 2.10, antes de seguir.

- [ ] **Passo 4: commit**

```bash
git add packages/ui/src/docs/3-conteudo-e-voz/3-TextosDaInterface.mdx
git commit -m "docs: textos da faixa de teste e do botão A+ (#36)"
```

### Tarefa 2.2: `InputDock` com câmera e microfone opcionais

Sem `onAbrirCamera`, o botão da câmera não aparece. Sem `onGravar`, o botão de enviar fica sempre no lugar do microfone. Assim o app não mostra botão que não funciona antes da #24.

**Arquivos:**
- Modificar: `frontend/packages/ui/src/components/InputDock/InputDock.tsx`, `InputDock.test.tsx`, `InputDock.stories.tsx`, `InputDock.mdx`

- [ ] **Passo 1: escrever o teste que falha**

Em `InputDock.test.tsx`, dentro do `describe`:

```tsx
  it('sem câmera e microfone, mostra só o campo e o botão de enviar', async () => {
    const onPerguntar = vi.fn();
    render(<InputDock destinoAtual="perguntar" onPerguntar={onPerguntar} />);
    expect(screen.queryByRole('button', { name: 'Fotografar a caixa' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Perguntar falando' })).not.toBeInTheDocument();
    await userEvent.type(screen.getByRole('textbox', { name: 'Sua pergunta' }), 'Para que serve a losartana?');
    await userEvent.click(screen.getByRole('button', { name: 'Perguntar' }));
    expect(onPerguntar).toHaveBeenCalledWith('Para que serve a losartana?');
  });

  it('sem microfone e com o campo vazio, enviar não pergunta nada', async () => {
    const onPerguntar = vi.fn();
    render(<InputDock destinoAtual="perguntar" onPerguntar={onPerguntar} />);
    await userEvent.click(screen.getByRole('button', { name: 'Perguntar' }));
    expect(onPerguntar).not.toHaveBeenCalled();
  });
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/ui exec vitest run --project unit src/components/InputDock`
Esperado: FAIL. O TypeScript do teste também reclama que `onAbrirCamera` e `onGravar` são obrigatórios.

- [ ] **Passo 3: implementar**

Em `InputDock.tsx`, nas props:

```tsx
  /** Abre a câmera (CameraCapture). Sem ela, o botão da câmera não aparece (até a #24). */
  onAbrirCamera?: () => void;
  /** Abre a gravação (VoiceRecorder). Sem ela, o botão de enviar fica no lugar do microfone. */
  onGravar?: () => void;
```

E no `form`, trocar o `IconButton` da câmera e o bloco `{temTexto ? ... : ...}` por:

```tsx
          {onAbrirCamera ? (
            <IconButton variante="primaria" icone={Camera} aria-label="Fotografar a caixa" onPress={onAbrirCamera} />
          ) : null}
          <AriaTextField value={pergunta} onChange={setPergunta} className="min-w-0 flex-1">
            <Label className="sr-only">{rotuloCampo}</Label>
            <Input placeholder={exemplo} enterKeyHint="send" className={classesDaEntrada} />
          </AriaTextField>
          {temTexto || !onGravar ? (
            <IconButton variante="primaria" icone={PaperPlaneRight} aria-label="Perguntar" type="submit" />
          ) : (
            <IconButton variante="primaria" icone={Microphone} aria-label="Perguntar falando" onPress={onGravar} />
          )}
```

- [ ] **Passo 4: story e página**

Em `InputDock.stories.tsx`, acrescentar:

```tsx
export const SemCameraEMicrofone: Story = {
  name: 'Sem câmera e microfone',
  args: { onAbrirCamera: undefined, onGravar: undefined },
  play: async ({ canvas }) => {
    await expect(canvas.queryByRole('button', { name: 'Fotografar a caixa' })).toBeNull();
    await expect(canvas.getByRole('button', { name: 'Perguntar' })).toBeInTheDocument();
  },
};
```

(Se a story importar `expect` de outro jeito, siga o padrão do arquivo.)

Em `InputDock.mdx`, na seção de props ou de estados, acrescentar:

```mdx
### Sem câmera e microfone

Enquanto a foto e a voz não existem (issue #24), o app não passa `onAbrirCamera` nem `onGravar`. Os dois botões somem e o de enviar fica sempre no lugar. Nunca mostre um botão que não funciona.

<Canvas of={Stories.SemCameraEMicrofone} />
```

- [ ] **Passo 5: rodar**

Run: `pnpm --filter @bula-clara/ui test && pnpm typecheck`
Esperado: tudo passa, inclusive o axe da story nova.

- [ ] **Passo 6: commit**

```bash
git add packages/ui/src/components/InputDock
git commit -m "feat: InputDock sem câmera e microfone enquanto a #24 não chega"
```

### Tarefa 2.3: `TextSizeButton`

O botão "A+" do canvas: borda de 2px na cor primária, 48px, texto "A+" em negrito. Alterna 100, 120 e 140% e volta a 100%.

**Arquivos:**
- Criar: `frontend/packages/ui/src/components/TextSizeButton/TextSizeButton.tsx`, `index.ts`, `TextSizeButton.test.tsx`, `TextSizeButton.stories.tsx`, `TextSizeButton.mdx`

- [ ] **Passo 1: escrever os testes que falham**

`TextSizeButton.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { proximaEscala, TextSizeButton } from './TextSizeButton';

describe('TextSizeButton', () => {
  it('alterna 100, 120, 140 e volta a 100', () => {
    expect(proximaEscala(100)).toBe(120);
    expect(proximaEscala(120)).toBe(140);
    expect(proximaEscala(140)).toBe(100);
  });

  it('o nome diz o tamanho atual', () => {
    render(<TextSizeButton escala={120} onMudar={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'Aumentar o texto, agora em 120%' })).toBeInTheDocument();
  });

  it('em 140%, o nome diz que volta ao normal', () => {
    render(<TextSizeButton escala={140} onMudar={vi.fn()} />);
    expect(screen.getByRole('button', { name: 'Voltar o texto ao tamanho normal' })).toBeInTheDocument();
  });

  it('o toque manda o próximo tamanho', async () => {
    const onMudar = vi.fn();
    render(<TextSizeButton escala={100} onMudar={onMudar} />);
    await userEvent.click(screen.getByRole('button'));
    expect(onMudar).toHaveBeenCalledWith(120);
  });

  it('nunca chama o botão de "A mais"', () => {
    render(<TextSizeButton escala={100} onMudar={vi.fn()} />);
    expect(screen.getByRole('button')).not.toHaveAccessibleName(/A mais/);
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/ui exec vitest run --project unit src/components/TextSizeButton`
Esperado: FAIL (o arquivo não existe).

- [ ] **Passo 3: implementar**

`TextSizeButton.tsx`:

```tsx
import { Button as AriaButton } from 'react-aria-components';

/** Tamanho do texto, em %, aplicado no <html> como data-escala. */
export type EscalaDoTexto = 100 | 120 | 140;

export interface TextSizeButtonProps {
  /** O tamanho atual. */
  escala: EscalaDoTexto;
  /** Recebe o próximo tamanho: 100 → 120 → 140 → 100. Quem guarda a escolha é o app. */
  onMudar: (proxima: EscalaDoTexto) => void;
}

export function proximaEscala(escala: EscalaDoTexto): EscalaDoTexto {
  if (escala === 100) return 120;
  if (escala === 120) return 140;
  return 100;
}

function nome(escala: EscalaDoTexto) {
  return escala === 140 ? 'Voltar o texto ao tamanho normal' : `Aumentar o texto, agora em ${escala}%`;
}

/** O "A+" do topo de toda tela. O leitor de tela ouve o nome com o tamanho atual, nunca "A mais". */
export function TextSizeButton({ escala, onMudar }: TextSizeButtonProps) {
  return (
    <AriaButton
      aria-label={nome(escala)}
      onPress={() => onMudar(proximaEscala(escala))}
      className={
        'inline-flex min-h-12 min-w-12 flex-none cursor-pointer items-center justify-center rounded-controle px-2 ' +
        'border-(length:--bc-borda-controle) border-action-primary bg-surface-default text-botao font-bold text-action-primary ' +
        'transition-colors duration-rapida ease-out outline-none data-focus-visible:foco-visivel ' +
        'data-hovered:bg-action-primary-subtle data-pressed:bg-action-primary-subtle alto-contraste:border-3 alto-contraste:border-text-default'
      }
    >
      <span aria-hidden="true">A+</span>
    </AriaButton>
  );
}
```

`index.ts`:

```ts
export { proximaEscala, TextSizeButton, type EscalaDoTexto, type TextSizeButtonProps } from './TextSizeButton';
```

- [ ] **Passo 4: story**

`TextSizeButton.stories.tsx`:

```tsx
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
```

- [ ] **Passo 5: página**

`TextSizeButton.mdx`, no mesmo formato das outras páginas de componente:

```mdx
import { ArgTypes, Canvas, Meta } from '@storybook/addon-docs/blocks';
import * as Stories from './TextSizeButton.stories';

<Meta of={Stories} />

# TextSizeButton

O botão "A+" do topo de toda tela. Cada toque aumenta o texto: 100, 120 e 140%. Em 140%, o próximo toque volta ao normal.

<Canvas of={Stories.Alternando} />

## Quando usar

Uma vez por tela, à direita da `TopBar`.

## Quando não usar

Para outros ajustes de leitura, como o alto contraste, que fica na tela Sobre.

## Anatomia

- Botão de 48px com borda de 2px na cor primária e o texto "A+" em negrito.
- O "A+" fica escondido do leitor de tela, que ouve o nome do botão.

## Props

<ArgTypes of={Stories} />

## Estados

Normal, com foco, com o ponteiro em cima e pressionado. O nome muda com o tamanho.

## Acessibilidade

- O nome segue o canvas: "Aumentar o texto, agora em 120%". Em 140%, "Voltar o texto ao tamanho normal". Nunca "A mais".
- O componente não guarda a escolha. O app guarda no `localStorage` e aplica `data-escala` no `<html>`.

## Conteúdo

Os nomes estão na página Conteúdo e voz/Textos da interface.

## Faça e não faça

- Faça: deixar o botão sempre no mesmo lugar, no topo à direita.
- Não faça: esconder o botão em telas de emergência. Quem está nervoso também precisa ler.
```

- [ ] **Passo 6: rodar**

Run: `pnpm --filter @bula-clara/ui test`
Esperado: tudo passa (o projeto `storybook` roda as stories novas com axe).

- [ ] **Passo 7: commit**

```bash
git add packages/ui/src/components/TextSizeButton
git commit -m "feat: TextSizeButton, o A+ do topo (#36)"
```

### Tarefa 2.4: `TopBar`

Como no canvas: o nome "Bula Clara" em negrito, na cor primária, levando para o início; ou o "Voltar" na ficha; o A+ à direita; uma linha de 3px na cor primária embaixo.

**Arquivos:**
- Criar: `frontend/packages/ui/src/components/TopBar/TopBar.tsx`, `index.ts`, `TopBar.test.tsx`, `TopBar.stories.tsx`, `TopBar.mdx`

- [ ] **Passo 1: escrever os testes que falham**

`TopBar.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { TopBar } from './TopBar';

describe('TopBar', () => {
  it('é o cabeçalho da página, com o nome levando ao início', () => {
    render(<TopBar />);
    expect(screen.getByRole('banner')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Bula Clara' })).toHaveAttribute('href', '/');
  });

  it('com onVoltar, mostra "Voltar" no lugar do nome', async () => {
    const onVoltar = vi.fn();
    render(<TopBar onVoltar={onVoltar} />);
    expect(screen.queryByRole('link', { name: 'Bula Clara' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Voltar' }));
    expect(onVoltar).toHaveBeenCalledOnce();
  });

  it('sem nome, fica só o que vem à direita', () => {
    render(
      <TopBar semNome>
        <button type="button">A+</button>
      </TopBar>,
    );
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'A+' })).toBeInTheDocument();
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/ui exec vitest run --project unit src/components/TopBar`
Esperado: FAIL.

- [ ] **Passo 3: implementar**

`TopBar.tsx`:

```tsx
import { ArrowLeft } from '@phosphor-icons/react';
import type { ReactNode } from 'react';
import { Link as AriaLink } from 'react-aria-components';
import { Button } from '../Button';

export interface TopBarProps {
  /** Para onde o nome leva. O app usa o RouterProvider do React Aria para navegar sem recarregar. */
  inicio?: string;
  /** Mostra "Voltar" no lugar do nome (ficha do remédio). */
  onVoltar?: () => void;
  /** Sem o nome à esquerda: na emergência, o topo tem só o controle de texto. */
  semNome?: boolean;
  /** O que fica à direita: o TextSizeButton. */
  children?: ReactNode;
}

/** A barra do topo de toda tela, com o nome ou o "Voltar" à esquerda e o A+ à direita. */
export function TopBar({ inicio = '/', onVoltar, semNome = false, children }: TopBarProps) {
  let esquerda: ReactNode = <span />;
  if (onVoltar) {
    esquerda = (
      <Button variante="discreta" icone={ArrowLeft} onPress={onVoltar}>
        Voltar
      </Button>
    );
  } else if (!semNome) {
    esquerda = (
      <AriaLink
        href={inicio}
        className="rounded-controle text-titulo-3 font-bold text-action-primary no-underline outline-none data-focus-visible:foco-visivel"
      >
        Bula Clara
      </AriaLink>
    );
  }
  return (
    <header className="flex items-center justify-between gap-2 border-b-3 border-action-primary bg-surface-default px-4 py-3">
      {esquerda}
      <div className="flex items-center gap-2">{children}</div>
    </header>
  );
}
```

`index.ts`:

```ts
export { TopBar, type TopBarProps } from './TopBar';
```

- [ ] **Passo 4: story e página**

`TopBar.stories.tsx`:

```tsx
import type { Meta, StoryObj } from '@storybook/react-vite';
import { expect, fn } from 'storybook/test';
import { TextSizeButton } from '../TextSizeButton';
import { TopBar } from './TopBar';

const meta = {
  title: 'Componentes/Domínio/TopBar',
  component: TopBar,
  parameters: { layout: 'fullscreen' },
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
  parameters: { viewport: { defaultViewport: 'mobile1' } },
  play: async ({ canvasElement }) => {
    await expect(canvasElement.scrollWidth).toBeLessThanOrEqual(canvasElement.clientWidth);
  },
};
```

`TopBar.mdx`:

```mdx
import { ArgTypes, Canvas, Meta } from '@storybook/addon-docs/blocks';
import * as Stories from './TopBar.stories';

<Meta of={Stories} />

# TopBar

A barra do topo de toda tela do app: o nome "Bula Clara" à esquerda, que leva ao início, e o controle de texto (A+) à direita.

<Canvas of={Stories.ComONome} />

## Quando usar

Uma vez por tela, sempre no alto, antes da faixa de emergência.

## Variações

Na ficha do remédio, o "Voltar" fica no lugar do nome.

<Canvas of={Stories.NaFicha} />

Na emergência, o topo tem só o A+. O cartão de emergência é a tela inteira.

<Canvas of={Stories.NaEmergencia} />

## Anatomia

- À esquerda: o nome, em negrito na cor primária, ou o botão "Voltar" (`Button` discreto com a seta).
- À direita: os controles que o app passar, hoje o `TextSizeButton`.
- Uma linha de 3px na cor primária embaixo, como no canvas.

## Props

<ArgTypes of={Stories} />

## Acessibilidade

- É o `banner` da página (`<header>`). O `SkipLink` vem antes dele.
- O nome é um link para o início, com foco visível.
- Com o texto em 140% e 320px de largura, nada sai da tela.

## Conteúdo

"Bula Clara" e "Voltar", como na página Conteúdo e voz/Textos da interface.
```

- [ ] **Passo 5: exportar os dois componentes**

Criar `frontend/packages/ui/src/grupos/moldura.ts`:

```ts
// Moldura do app (spec do app web, #36).
export * from '../components/TextSizeButton';
export * from '../components/TopBar';
```

E em `frontend/packages/ui/src/index.ts`, no fim:

```ts
export * from './grupos/moldura';
```

- [ ] **Passo 6: changeset**

`frontend/.changeset/moldura-do-app.md`:

```md
---
'@bula-clara/ui': minor
---

Moldura do app: TopBar (nome ou Voltar e o A+) e TextSizeButton (100, 120 e 140%). O InputDock passa a esconder a câmera e o microfone quando o app não passa as funções.
```

- [ ] **Passo 7: rodar**

Run: `pnpm --filter @bula-clara/ui test && pnpm lint && pnpm typecheck && pnpm build-storybook`
Esperado: tudo passa.

- [ ] **Passo 8: commit**

```bash
git add packages/ui/src .changeset/moldura-do-app.md
git commit -m "feat: TopBar, a barra do topo do app (#36)"
```

### Tarefa 2.5: o pacote `apps/web`

**Arquivos:**
- Criar: `frontend/apps/web/package.json`, `tsconfig.json`, `vite.config.ts`, `vitest.config.ts`, `index.html`, `src/estilos.css`, `src/test/setup.ts`, `src/vite-env.d.ts`

- [ ] **Passo 1: `package.json`**

```json
{
  "name": "@bula-clara/web",
  "version": "0.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest run",
    "typecheck": "tsc -p tsconfig.json",
    "orcamento": "node scripts/orcamento.mjs",
    "e2e": "playwright test",
    "e2e:ponta-a-ponta": "playwright test -c playwright.ponta-a-ponta.config.ts"
  },
  "dependencies": {
    "@bula-clara/tokens": "workspace:*",
    "@bula-clara/ui": "workspace:*",
    "@phosphor-icons/react": "^2.1.10",
    "react": "^19.3.1",
    "react-aria-components": "^1.22.1",
    "react-dom": "^19.3.1"
  },
  "devDependencies": {
    "@tailwindcss/vite": "^4.3.5",
    "@testing-library/jest-dom": "^8.0.0",
    "@testing-library/react": "^16.3.3",
    "@testing-library/user-event": "^14.6.13",
    "@types/node": "^26.6.7",
    "@types/react": "^19.3.1",
    "@types/react-dom": "^19.3.0",
    "@vitejs/plugin-react": "^6.3.0",
    "jsdom": "^31.0.1",
    "tailwindcss": "^4.3.5",
    "vite": "^8.3.8",
    "vitest": "5.1.1"
  }
}
```

As versões repetidas são as mesmas do `packages/ui`. As novas são instaladas pelo pnpm, que escolhe a versão atual:

```bash
pnpm install
pnpm --filter @bula-clara/web add react-router @tanstack/react-query zod
pnpm --filter @bula-clara/web add -D @playwright/test @axe-core/playwright
```

Confira no `package.json` que entraram `react-router` 7, `@tanstack/react-query` 5 e `zod` 4. O código deste plano usa as APIs dessas versões.

- [ ] **Passo 2: configurações**

`tsconfig.json`:

```json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "types": ["vite/client", "@testing-library/jest-dom/vitest", "node"]
  },
  "include": ["src", "e2e", "scripts", "vite.config.ts", "vitest.config.ts", "playwright.config.ts", "playwright.ponta-a-ponta.config.ts"]
}
```

`vite.config.ts`:

```ts
import tailwindcss from '@tailwindcss/vite';
import react from '@vitejs/plugin-react';
import { defineConfig, type ProxyOptions } from 'vite';

// O app chama /api; o proxy tira o /api e manda para o FastAPI. Vale no dev e no preview.
const proxy: Record<string, ProxyOptions> = {
  '/api': {
    target: process.env.BULA_API ?? 'http://127.0.0.1:8000',
    changeOrigin: true,
    rewrite: (caminho) => caminho.replace(/^\/api/, ''),
  },
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy },
  preview: { proxy },
});
```

`vitest.config.ts`:

```ts
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
    setupFiles: ['./src/test/setup.ts'],
  },
});
```

`src/test/setup.ts`:

```ts
import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach, vi } from 'vitest';

afterEach(() => {
  cleanup();
  localStorage.clear();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});
```

`src/vite-env.d.ts`:

```ts
/// <reference types="vite/client" />
```

`index.html`:

```html
<!doctype html>
<html lang="pt-BR">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="referrer" content="no-referrer" />
    <meta name="theme-color" content="#1351B4" />
    <title>Bula Clara</title>
  </head>
  <body>
    <div id="raiz"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

`src/estilos.css`:

```css
@import '@bula-clara/ui/styles.css';

/* As classes usadas nas telas do app também entram no CSS gerado. */
@source './';
```

- [ ] **Passo 3: conferir que o workspace enxerga o app**

Run: `pnpm --filter @bula-clara/web exec tsc --version && pnpm -r ls --depth -1 | grep web`
Esperado: a versão do TypeScript e a linha `@bula-clara/web`.

- [ ] **Passo 4: commit**

```bash
git add apps/web/package.json apps/web/tsconfig.json apps/web/vite.config.ts apps/web/vitest.config.ts apps/web/index.html apps/web/src/estilos.css apps/web/src/test apps/web/src/vite-env.d.ts pnpm-lock.yaml
git commit -m "feat: pacote do app web (#36)"
```

### Tarefa 2.6: o contrato no app (zod)

Os mesmos campos do `bula_clara/contrato.py`. Campo opcional que o backend manda como `null` vira `undefined` na validação, para os tipos ficarem iguais aos da spec.

**Arquivos:**
- Criar: `frontend/apps/web/src/dados/contrato.ts`, `contrato.test.ts`

- [ ] **Passo 1: escrever os testes que falham**

`contrato.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { esquemaFicha, esquemaResposta, esquemaSaude } from './contrato';

const cenarios = import.meta.glob<{ default: unknown }>('../../e2e/cenarios/*.json', { eager: true });

function nomeDo(caminho: string) {
  return caminho.split('/').pop()?.replace('.json', '') ?? caminho;
}

describe('contrato', () => {
  it('existe pelo menos um cenário de cada tipo', () => {
    expect(Object.keys(cenarios).length).toBeGreaterThanOrEqual(13);
  });

  it.each(Object.entries(cenarios))('o cenário %s passa no zod', (caminho, modulo) => {
    const nome = nomeDo(caminho);
    const esquema = nome === 'saude' ? esquemaSaude : nome.startsWith('ficha-') ? esquemaFicha : esquemaResposta;
    const lido = esquema.safeParse(modulo.default);
    expect(lido.error?.issues ?? []).toEqual([]);
  });

  it('tipo desconhecido não passa', () => {
    expect(esquemaResposta.safeParse({ tipo: 'outra', aviso_legal: 'x' }).success).toBe(false);
  });

  it('campo a mais não passa', () => {
    const interacao = cenarios['../../e2e/cenarios/interacao.json']?.default as Record<string, unknown>;
    expect(esquemaResposta.safeParse({ ...interacao, resposta_llm: 'vazou' }).success).toBe(false);
  });

  it('null em campo opcional vira undefined', () => {
    const r = esquemaResposta.parse(cenarios['../../e2e/cenarios/interacao.json']?.default);
    expect(r.tipo === 'resposta' && r.trace).toBeUndefined();
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test`
Esperado: FAIL (`./contrato` não existe).

- [ ] **Passo 3: implementar**

`contrato.ts`:

```ts
// O contrato com a API (docs/app-web.md, seção Contrato). Os mesmos campos de bula_clara/contrato.py.
// Os cenários gravados em e2e/cenarios passam por aqui e pelo Pydantic: se um lado mudar, o CI quebra.
import { z } from 'zod';

/** Campo que o backend manda como null quando não tem: vira undefined, como na spec. */
function opcional<T extends z.ZodType>(esquema: T) {
  return esquema.nullish().transform((valor) => valor ?? undefined);
}

export const esquemaSaude = z.strictObject({
  ok: z.boolean(),
  llm: z.string(),
  dados_de_exemplo: z.boolean(),
  aviso_legal: z.string(),
});

const esquemaContato = z.strictObject({
  numero: z.string(),
  nome: z.string(),
  detalhe: opcional(z.string()),
});

const esquemaTrecho = z.strictObject({
  numero: z.number().int().min(1),
  medicamento: z.string(),
  secao: z.number().int().min(1).max(9),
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
  frase_resposta: z.string().min(1),
  explicacao: z.string(),
  avisos: z.array(z.string()),
  medicamentos: z.array(z.string()),
  considerados_da_lista: z.array(z.string()),
  interacoes: z.array(esquemaInteracao),
  trechos: z.array(esquemaTrecho),
  bulas: z.array(z.strictObject({ medicamento: z.string(), versao: z.string().nullable() })),
  passos: z.array(z.string()),
  aviso_legal: z.string(),
  trace: opcional(esquemaTrace),
});

const esquemaEmergencia = z.strictObject({
  tipo: z.literal('emergencia'),
  categoria_risco: z.literal('emergencia'),
  titulo: z.string(),
  mensagem: z.string(),
  contatos: z.array(esquemaContato).min(1),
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
  versao: z.string().nullable(),
  secoes: z.array(z.strictObject({ numero: z.number().int().min(1).max(9), pergunta: z.string(), texto: z.string() })),
});

export const esquemaRemedioDaBase = z.strictObject({ id: z.string(), nome: z.string() });

export type Saude = z.infer<typeof esquemaSaude>;
export type Resposta = z.infer<typeof esquemaResposta>;
export type RespostaNormal = z.infer<typeof esquemaNormal>;
export type RespostaEmergencia = z.infer<typeof esquemaEmergencia>;
export type RespostaBloqueio = z.infer<typeof esquemaBloqueio>;
export type RespostaSemResposta = z.infer<typeof esquemaSemResposta>;
export type Interacao = z.infer<typeof esquemaInteracao>;
export type Ficha = z.infer<typeof esquemaFicha>;
export type RemedioDaBase = z.infer<typeof esquemaRemedioDaBase>;

export interface PerguntaEnviada {
  pergunta: string;
  medicamentos_em_uso: string[];
}
```

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck`
Esperado: tudo passa. Se um cenário falhar, a mensagem mostra o campo: a diferença está entre este arquivo e o `contrato.py`. Corrija o lado errado, nunca o cenário à mão.

- [ ] **Passo 5: commit**

```bash
git add apps/web/src/dados
git commit -m "feat: contrato da API no app, validado com os cenários gravados (#36)"
```

### Tarefa 2.7: o cliente da API

**Arquivos:**
- Criar: `frontend/apps/web/src/dados/cliente.ts`, `cliente.test.ts`, `index.ts`

- [ ] **Passo 1: escrever os testes que falham**

`cliente.test.ts`:

```ts
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { z } from 'zod';
import { ErroDoCliente, foiCancelada, pedir } from './cliente';

const esquema = z.strictObject({ ok: z.boolean() });

function respostaJson(corpo: unknown, status = 200) {
  return new Response(JSON.stringify(corpo), { status, headers: { 'Content-Type': 'application/json' } });
}

/** fetch que só termina quando o sinal for cancelado. */
function fetchParado() {
  return vi.fn((_url: string, opcoes: RequestInit) =>
    new Promise<Response>((_resolve, rejeitar) => {
      opcoes.signal?.addEventListener('abort', () => rejeitar(opcoes.signal?.reason));
    }),
  );
}

describe('pedir', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('chama /api e valida a resposta', async () => {
    const fetch = vi.fn(async () => respostaJson({ ok: true }));
    vi.stubGlobal('fetch', fetch);
    await expect(pedir('/saude', esquema)).resolves.toEqual({ ok: true });
    expect(fetch).toHaveBeenCalledWith('/api/saude', expect.objectContaining({ method: 'GET', cache: 'no-store' }));
  });

  it('manda o corpo em JSON no POST', async () => {
    const fetch = vi.fn(async () => respostaJson({ ok: true }));
    vi.stubGlobal('fetch', fetch);
    await pedir('/perguntar', esquema, { metodo: 'POST', corpo: { pergunta: 'x' } });
    expect(fetch).toHaveBeenCalledWith(
      '/api/perguntar',
      expect.objectContaining({ body: '{"pergunta":"x"}', headers: { 'Content-Type': 'application/json' } }),
    );
  });

  it('resposta fora do contrato é erro de formato', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({ ok: 'sim' })));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'formato' });
  });

  it('erro 500 é erro de rede; 422 é de formato', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 500)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'rede' });
    vi.stubGlobal('fetch', vi.fn(async () => respostaJson({}, 422)));
    await expect(pedir('/saude', esquema)).rejects.toMatchObject({ tipo: 'formato' });
  });

  it('passou do tempo máximo, é erro de rede', async () => {
    vi.stubGlobal('fetch', fetchParado());
    const pedido = pedir('/perguntar', esquema, { tempoMaximoMs: 90_000 });
    const conferencia = expect(pedido).rejects.toBeInstanceOf(ErroDoCliente);
    await vi.advanceTimersByTimeAsync(90_000);
    await conferencia;
  });

  it('cancelado por quem chamou, não é erro de tela', async () => {
    vi.stubGlobal('fetch', fetchParado());
    const controle = new AbortController();
    const pedido = pedir('/perguntar', esquema, { sinal: controle.signal });
    controle.abort();
    const erro = await pedido.catch((e: unknown) => e);
    expect(foiCancelada(erro)).toBe(true);
    expect(erro).not.toBeInstanceOf(ErroDoCliente);
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/dados/cliente`
Esperado: FAIL.

- [ ] **Passo 3: implementar**

`cliente.ts`:

```ts
import type { z } from 'zod';

/** `rede`: a API não respondeu a tempo ou caiu. `formato`: respondeu algo fora do contrato. */
export type TipoDeErro = 'rede' | 'formato';

export class ErroDoCliente extends Error {
  readonly tipo: TipoDeErro;

  constructor(tipo: TipoDeErro, mensagem: string, opcoes?: ErrorOptions) {
    super(mensagem, opcoes);
    this.name = 'ErroDoCliente';
    this.tipo = tipo;
  }
}

/** Uma LLM na CPU pode levar dezenas de segundos: a pergunta espera até 90 s, o resto até 15 s. */
export const TEMPO_MAXIMO = { perguntar: 90_000, padrao: 15_000 } as const;

interface Pedido {
  metodo?: 'GET' | 'POST';
  corpo?: unknown;
  tempoMaximoMs?: number;
  /** Para quem chamou poder cancelar (a pessoa saiu da tela ou mandou outra pergunta). */
  sinal?: AbortSignal;
}

export function foiCancelada(erro: unknown): boolean {
  return erro instanceof Error && erro.name === 'AbortError';
}

function cancelamento(sinal: AbortSignal): unknown {
  return sinal.reason ?? new DOMException('Cancelada', 'AbortError');
}

/** Chama a API em /api, com tempo máximo, cancelamento e validação pelo contrato. */
export async function pedir<T>(
  caminho: string,
  esquema: z.ZodType<T>,
  { metodo = 'GET', corpo, tempoMaximoMs = TEMPO_MAXIMO.padrao, sinal }: Pedido = {},
): Promise<T> {
  if (sinal?.aborted) throw cancelamento(sinal);
  const controle = new AbortController();
  const aoCancelar = () => controle.abort(sinal ? cancelamento(sinal) : undefined);
  sinal?.addEventListener('abort', aoCancelar, { once: true });
  const relogio = setTimeout(() => controle.abort(new DOMException('Tempo esgotado', 'TimeoutError')), tempoMaximoMs);

  let resposta: Response;
  try {
    resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: corpo === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      signal: controle.signal,
      cache: 'no-store',
    });
  } catch (erro) {
    if (sinal?.aborted) throw cancelamento(sinal);
    throw new ErroDoCliente('rede', 'A API não respondeu', { cause: erro });
  } finally {
    clearTimeout(relogio);
    sinal?.removeEventListener('abort', aoCancelar);
  }

  if (!resposta.ok) {
    throw new ErroDoCliente(resposta.status >= 500 ? 'rede' : 'formato', `A API respondeu ${resposta.status}`);
  }
  let json: unknown;
  try {
    json = await resposta.json();
  } catch (erro) {
    throw new ErroDoCliente('formato', 'A resposta não é JSON', { cause: erro });
  }
  const lido = esquema.safeParse(json);
  if (!lido.success) throw new ErroDoCliente('formato', 'A resposta está fora do contrato', { cause: lido.error });
  return lido.data;
}
```

`index.ts`:

```ts
import { useQuery } from '@tanstack/react-query';
import { z } from 'zod';
import { pedir, TEMPO_MAXIMO } from './cliente';
import {
  esquemaFicha,
  esquemaRemedioDaBase,
  esquemaResposta,
  esquemaSaude,
  type PerguntaEnviada,
} from './contrato';

export * from './contrato';
export { ErroDoCliente, foiCancelada, type TipoDeErro } from './cliente';

export function saude(sinal?: AbortSignal) {
  return pedir('/saude', esquemaSaude, { sinal });
}

export function perguntar(entrada: PerguntaEnviada, sinal?: AbortSignal) {
  return pedir('/perguntar', esquemaResposta, {
    metodo: 'POST',
    corpo: entrada,
    tempoMaximoMs: TEMPO_MAXIMO.perguntar,
    sinal,
  });
}

export function buscarFicha(id: string, sinal?: AbortSignal) {
  return pedir(`/medicamentos/${encodeURIComponent(id)}`, esquemaFicha, { sinal });
}

export function listarRemedios(sinal?: AbortSignal) {
  return pedir('/medicamentos', z.array(esquemaRemedioDaBase), { sinal });
}

/** A saúde da API, usada pela faixa de teste e pelo aviso legal das telas de erro. */
export function useSaude() {
  return useQuery({ queryKey: ['saude'], queryFn: ({ signal }) => saude(signal), staleTime: 5 * 60_000 });
}
```

`lerCaixa` e `transcrever` entram com a #24.

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add apps/web/src/dados
git commit -m "feat: cliente da API com tempo máximo, cancelamento e validação (#36)"
```

### Tarefa 2.8: preferências de leitura e a lista de remédios

**Arquivos:**
- Criar: `frontend/apps/web/src/estado/preferencias.ts`, `preferencias.test.ts`, `listaDeRemedios.ts`, `listaDeRemedios.test.ts`

- [ ] **Passo 1: escrever os testes que falham**

`preferencias.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { iniciarPreferencias, lerPreferencias, mudarContraste, mudarEscala } from './preferencias';

describe('preferências', () => {
  it('sem nada salvo: 100% e o contraste do sistema', () => {
    iniciarPreferencias();
    expect(lerPreferencias()).toEqual({ escala: 100, contraste: null });
    expect(document.documentElement.dataset.escala).toBe('100');
    expect(document.documentElement.dataset.contraste).toBeUndefined();
  });

  it('a escala fica salva e vai para o <html>', () => {
    mudarEscala(140);
    expect(localStorage.getItem('bula-clara:escala')).toBe('140');
    expect(document.documentElement.dataset.escala).toBe('140');
    iniciarPreferencias();
    expect(lerPreferencias().escala).toBe(140);
  });

  it('o contraste fica salvo e vai para o <html>', () => {
    mudarContraste('alto');
    expect(document.documentElement.dataset.contraste).toBe('alto');
    expect(localStorage.getItem('bula-clara:contraste')).toBe('alto');
  });

  it('valor estranho no localStorage volta ao padrão', () => {
    localStorage.setItem('bula-clara:escala', '999');
    localStorage.setItem('bula-clara:contraste', 'roxo');
    iniciarPreferencias();
    expect(lerPreferencias()).toEqual({ escala: 100, contraste: null });
  });
});
```

`listaDeRemedios.test.ts`:

```ts
import { describe, expect, it } from 'vitest';
import { lerListaDeRemedios } from './listaDeRemedios';

describe('lista de remédios', () => {
  it('vazia quando não há nada', () => {
    expect(lerListaDeRemedios()).toEqual([]);
  });

  it('lê do sessionStorage e, com consentimento, do localStorage', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Losartana']));
    expect(lerListaDeRemedios()).toEqual(['Losartana']);
    localStorage.setItem('bula-clara:remedios', JSON.stringify(['Metformina']));
    expect(lerListaDeRemedios()).toEqual(['Metformina']);
  });

  it('ignora o que não é lista de nomes e respeita os limites da API', () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['ok', 3, 'x'.repeat(81), ...Array(30).fill('a')]));
    const lista = lerListaDeRemedios();
    expect(lista.length).toBe(20);
    expect(lista.every((nome) => typeof nome === 'string' && nome.length <= 80)).toBe(true);
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/estado`
Esperado: FAIL.

- [ ] **Passo 3: implementar**

`preferencias.ts`:

```ts
// A+ e contraste: preferência de leitura, não dado de saúde, então ficam no localStorage sem pedir
// consentimento (docs/app-web.md). Vão para o <html> como data-escala e data-contraste.
import type { EscalaDoTexto } from '@bula-clara/ui';
import { useSyncExternalStore } from 'react';

export type Contraste = 'padrao' | 'alto';

export interface Preferencias {
  escala: EscalaDoTexto;
  /** null: segue o prefers-contrast do sistema. */
  contraste: Contraste | null;
}

const CHAVE_ESCALA = 'bula-clara:escala';
const CHAVE_CONTRASTE = 'bula-clara:contraste';

function ler(chave: string): string | null {
  try {
    return localStorage.getItem(chave);
  } catch {
    return null;
  }
}

function salvar(chave: string, valor: string) {
  try {
    localStorage.setItem(chave, valor);
  } catch {
    // Navegador sem armazenamento: a preferência vale só até fechar a página.
  }
}

function lerDoArmazenamento(): Preferencias {
  const escala = Number(ler(CHAVE_ESCALA));
  const contraste = ler(CHAVE_CONTRASTE);
  return {
    escala: escala === 120 || escala === 140 ? escala : 100,
    contraste: contraste === 'alto' || contraste === 'padrao' ? contraste : null,
  };
}

let atuais: Preferencias = { escala: 100, contraste: null };
const ouvintes = new Set<() => void>();

function aplicar() {
  const html = document.documentElement;
  html.dataset.escala = String(atuais.escala);
  if (atuais.contraste) html.dataset.contraste = atuais.contraste;
  else delete html.dataset.contraste;
  ouvintes.forEach((ouvinte) => ouvinte());
}

/** Chamado no main.tsx, antes de montar o app, para a primeira tela já sair no tamanho certo. */
export function iniciarPreferencias() {
  atuais = lerDoArmazenamento();
  aplicar();
}

export function lerPreferencias(): Preferencias {
  return atuais;
}

export function mudarEscala(escala: EscalaDoTexto) {
  atuais = { ...atuais, escala };
  salvar(CHAVE_ESCALA, String(escala));
  aplicar();
}

export function mudarContraste(contraste: Contraste) {
  atuais = { ...atuais, contraste };
  salvar(CHAVE_CONTRASTE, contraste);
  aplicar();
}

function assinar(ouvinte: () => void) {
  ouvintes.add(ouvinte);
  return () => ouvintes.delete(ouvinte);
}

export function usePreferencias(): Preferencias {
  return useSyncExternalStore(assinar, lerPreferencias);
}
```

`listaDeRemedios.ts`:

```ts
// A lista "Meus remédios". A tela que edita a lista (com o consentimento e o "Apagar tudo") é da issue
// de Meus remédios. Aqui fica só a leitura que cada pergunta usa (medicamentos_em_uso).
// Com "Lembrar neste aparelho" ligado, a lista está no localStorage; senão, no sessionStorage.
export const CHAVE_DA_LISTA = 'bula-clara:remedios';

function lerDe(area: Storage): string[] | null {
  try {
    const bruto = area.getItem(CHAVE_DA_LISTA);
    if (bruto === null) return null;
    const lido: unknown = JSON.parse(bruto);
    if (!Array.isArray(lido)) return null;
    return lido.filter((nome): nome is string => typeof nome === 'string' && nome.length > 0 && nome.length <= 80);
  } catch {
    return null;
  }
}

/** Os nomes da lista, nos limites da API (até 20, de até 80 caracteres). */
export function lerListaDeRemedios(): string[] {
  return (lerDe(localStorage) ?? lerDe(sessionStorage) ?? []).slice(0, 20);
}
```

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add apps/web/src/estado
git commit -m "feat: preferências de leitura e leitura da lista de remédios (#36)"
```

### Tarefa 2.9: moldura, rotas e as telas do grupo ainda vazias

**Arquivos:**
- Criar: `frontend/apps/web/src/moldura/foco.ts`, `FaixaDeTeste.tsx`, `Moldura.tsx`, `Moldura.test.tsx`
- Criar: `frontend/apps/web/src/App.tsx`, `src/main.tsx`, `src/test/renderizar.tsx`
- Criar: `frontend/apps/web/src/rotas/Perguntar/Perguntar.tsx`, `rotas/MeusRemedios/MeusRemedios.tsx`, `rotas/Sobre/Sobre.tsx`

- [ ] **Passo 1: o auxiliar de teste**

`src/test/renderizar.tsx`:

```tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router';
import { rotas } from '../App';

/** Monta o app inteiro numa rota, com o roteador em memória e sem repetir pedidos que falham. */
export function renderizar(caminho = '/', estado?: unknown) {
  const roteador = createMemoryRouter(rotas, { initialEntries: [{ pathname: caminho, state: estado }] });
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const resultado = render(
    <QueryClientProvider client={cliente}>
      <RouterProvider router={roteador} />
    </QueryClientProvider>,
  );
  return { ...resultado, roteador, cliente };
}
```

E `src/test/simularApi.ts`, que troca o `fetch` por respostas prontas. Os testes de unidade simulam a API pelo `fetch`, e não com `vi.mock` do módulo de dados, porque o `useSaude` chama o `saude` de dentro do mesmo módulo:

```ts
import { vi } from 'vitest';

type Resposta = unknown | Error | (() => Promise<Response>);

/** Responde cada caminho da API ("/saude", "/perguntar") com o dado, o erro ou a função dada. */
export function simularApi(respostas: Record<string, Resposta>) {
  const fetch = vi.fn<(url: string, opcoes?: RequestInit) => Promise<Response>>(async (url) => {
    const resposta = respostas[url.replace(/^\/api/, '')];
    if (resposta === undefined || resposta instanceof Error) throw resposta ?? new TypeError('Failed to fetch');
    if (typeof resposta === 'function') return (resposta as () => Promise<Response>)();
    return new Response(JSON.stringify(resposta), { status: 200, headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetch);
  return fetch;
}
```

- [ ] **Passo 2: escrever os testes que falham**

`src/moldura/Moldura.test.tsx`:

```tsx
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import saudeDeExemplo from '../../e2e/cenarios/saude.json';
import { iniciarPreferencias } from '../estado/preferencias';
import { renderizar } from '../test/renderizar';
import { simularApi } from '../test/simularApi';

const deVerdade = { ...saudeDeExemplo, llm: 'ollama:qwen2.5:1.5b', dados_de_exemplo: false };

describe('Moldura', () => {
  beforeEach(() => {
    iniciarPreferencias();
    simularApi({ '/saude': saudeDeExemplo });
  });

  it('tem o pular conteúdo, o topo, a faixa de emergência e a navegação', async () => {
    renderizar('/');
    expect(screen.getByRole('link', { name: 'Pular para o conteúdo' })).toHaveAttribute('href', '#conteudo');
    expect(screen.getByRole('banner')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeInTheDocument();
    expect(screen.getByRole('navigation', { name: 'Principal' })).toBeInTheDocument();
    expect(screen.getByRole('main')).toHaveAttribute('id', 'conteudo');
  });

  it('o título da aba é fixo por tela', () => {
    renderizar('/sobre');
    expect(document.title).toBe('Bula Clara · Sobre');
  });

  it('mostra a faixa de teste com o LLM mock', async () => {
    renderizar('/');
    expect(await screen.findByText('Versão de teste')).toBeInTheDocument();
  });

  it('esconde a faixa de teste com LLM e bulas de verdade', async () => {
    simularApi({ '/saude': deVerdade });
    renderizar('/');
    await waitFor(() => expect(screen.queryByText('Versão de teste')).not.toBeInTheDocument());
  });

  it('com o /saude fora do ar, a faixa continua', async () => {
    const fetch = simularApi({ '/saude': new TypeError('Failed to fetch') });
    renderizar('/');
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(screen.getByText('Versão de teste')).toBeInTheDocument();
  });

  it('o A+ aumenta o texto e guarda a escolha', async () => {
    renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Aumentar o texto, agora em 100%' }));
    expect(document.documentElement.dataset.escala).toBe('120');
    expect(localStorage.getItem('bula-clara:escala')).toBe('120');
  });

  it('ao trocar de tela, o foco vai para o título', async () => {
    renderizar('/');
    await userEvent.click(screen.getByRole('link', { name: 'Sobre' }));
    expect(await screen.findByRole('heading', { level: 1, name: 'Sobre' })).toHaveFocus();
  });

  it.each([
    ['/meus-remedios', 'Meus remédios'],
    ['/sobre', 'Sobre'],
  ])('%s já existe, só com o título', (caminho, titulo) => {
    renderizar(caminho);
    expect(screen.getByRole('heading', { level: 1, name: titulo })).toBeInTheDocument();
  });

  it('rota desconhecida volta ao início', () => {
    const { roteador } = renderizar('/qualquer-coisa');
    expect(roteador.state.location.pathname).toBe('/');
  });
});
```

- [ ] **Passo 3: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/moldura`
Esperado: FAIL (os arquivos não existem).

- [ ] **Passo 4: implementar o foco e a faixa de teste**

`src/moldura/foco.ts`:

```ts
/** Leva o foco ao título principal (h1) da tela. Sem h1 (resposta ainda carregando), vai ao <main>. */
export function focarTituloPrincipal() {
  const alvo = document.querySelector<HTMLElement>('#conteudo h1') ?? document.getElementById('conteudo');
  if (!alvo) return;
  if (!alvo.hasAttribute('tabindex')) alvo.setAttribute('tabindex', '-1');
  alvo.focus();
}
```

`src/moldura/FaixaDeTeste.tsx`:

```tsx
import { Alert } from '@bula-clara/ui';
import { useSaude } from '../dados';

/**
 * Aparece sempre que o /saude não confirmar LLM de verdade e bulas reais: carregando, com erro,
 * com o LLM mock ou com os dados de exemplo. Textos: Conteúdo e voz/Textos da interface.
 */
export function FaixaDeTeste() {
  const { data } = useSaude();
  const deVerdade = data !== undefined && data.llm !== 'mock' && !data.dados_de_exemplo;
  if (deVerdade) return null;
  return (
    <div className="px-4 pt-4">
      <Alert tom="info" nivelTitulo={2} titulo="Versão de teste">
        As respostas ainda não servem como orientação de saúde.
      </Alert>
    </div>
  );
}
```

- [ ] **Passo 5: implementar a moldura**

`src/moldura/Moldura.tsx`:

```tsx
import { EmergencyBar, InputDock, SkipLink, TextSizeButton, TopBar, type DestinoPrincipal } from '@bula-clara/ui';
import { useEffect, type ReactNode } from 'react';
import { mudarEscala, usePreferencias } from '../estado/preferencias';
import { FaixaDeTeste } from './FaixaDeTeste';

export interface MolduraProps {
  /** Nome da tela no título da aba ("Bula Clara · Resposta"). Nunca leva nome de remédio. */
  titulo: string;
  /** `nome`: "Bula Clara" à esquerda. `voltar`: o "Voltar" (ficha). `so-texto`: só o A+ (emergência). */
  topo?: 'nome' | 'voltar' | 'so-texto';
  onVoltar?: () => void;
  /** A faixa "Emergência? Ligue 192". Só a tela de emergência tira, porque o cartão já é a emergência. */
  faixaDeEmergencia?: boolean;
  /** A navegação de baixo e, se vier `onPerguntar`, a caixa de pergunta. `null`: nada embaixo. */
  rodape?: { destino: DestinoPrincipal; onPerguntar?: (pergunta: string) => void; rotuloCampo?: string } | null;
  children: ReactNode;
}

/** O que o canvas repete em toda tela (docs/app-web.md, seção Moldura). */
export function Moldura({
  titulo,
  topo = 'nome',
  onVoltar,
  faixaDeEmergencia = true,
  rodape = null,
  children,
}: MolduraProps) {
  const { escala } = usePreferencias();

  useEffect(() => {
    document.title = `Bula Clara · ${titulo}`;
  }, [titulo]);

  return (
    <div className="flex min-h-dvh flex-col bg-surface-default">
      <SkipLink />
      <TopBar onVoltar={topo === 'voltar' ? onVoltar : undefined} semNome={topo === 'so-texto'}>
        <TextSizeButton escala={escala} onMudar={mudarEscala} />
      </TopBar>
      {faixaDeEmergencia ? <EmergencyBar /> : null}
      <FaixaDeTeste />
      <main id="conteudo" className="flex flex-1 flex-col gap-4 px-4 py-6 outline-none">
        {children}
      </main>
      {rodape ? (
        <div className="sticky bottom-0">
          {rodape.onPerguntar ? (
            <InputDock destinoAtual={rodape.destino} onPerguntar={rodape.onPerguntar} rotuloCampo={rodape.rotuloCampo} />
          ) : (
            <InputDock destinoAtual={rodape.destino} onPerguntar={() => undefined} mostrarCaixa={false} />
          )}
        </div>
      ) : null}
    </div>
  );
}
```

- [ ] **Passo 6: as telas desta fase**

`src/rotas/Perguntar/Perguntar.tsx` (a caixa de pergunta entra na fase 3):

```tsx
import { Heading, Text } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

export function Perguntar() {
  return (
    <Moldura titulo="Perguntar" rodape={{ destino: 'perguntar' }}>
      <Heading nivel={1}>Tire sua dúvida sobre um remédio</Heading>
      <Text>Eu explico a bula oficial da ANVISA com palavras simples.</Text>
    </Moldura>
  );
}
```

`src/rotas/MeusRemedios/MeusRemedios.tsx`:

```tsx
import { Heading } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

/** Só o título por enquanto: a tela é da issue de Meus remédios. */
export function MeusRemedios() {
  return (
    <Moldura titulo="Meus remédios" rodape={{ destino: 'remedios' }}>
      <Heading nivel={1}>Meus remédios</Heading>
    </Moldura>
  );
}
```

`src/rotas/Sobre/Sobre.tsx`:

```tsx
import { Heading } from '@bula-clara/ui';
import { Moldura } from '../../moldura/Moldura';

/** Só o título por enquanto: a tela é da issue de Sobre. */
export function Sobre() {
  return (
    <Moldura titulo="Sobre" rodape={{ destino: 'sobre' }}>
      <Heading nivel={1}>Sobre</Heading>
    </Moldura>
  );
}
```

- [ ] **Passo 7: as rotas e a entrada do app**

`src/App.tsx`:

```tsx
import { ToastRegion } from '@bula-clara/ui';
import { useEffect, useRef } from 'react';
import { RouterProvider as AriaRouterProvider } from 'react-aria-components';
import { Navigate, Outlet, useHref, useLocation, useNavigate, type RouteObject } from 'react-router';
import { focarTituloPrincipal } from './moldura/foco';
import { MeusRemedios } from './rotas/MeusRemedios/MeusRemedios';
import { Perguntar } from './rotas/Perguntar/Perguntar';
import { Sobre } from './rotas/Sobre/Sobre';

/** Ao trocar de tela, o foco vai para o título (regra 6). Na primeira tela, o navegador decide. */
function useFocoAoNavegar() {
  const { key } = useLocation();
  const primeira = useRef(true);
  useEffect(() => {
    if (primeira.current) {
      primeira.current = false;
      return;
    }
    focarTituloPrincipal();
  }, [key]);
}

function RaizDoApp() {
  const navigate = useNavigate();
  useFocoAoNavegar();
  return (
    <AriaRouterProvider navigate={navigate} useHref={useHref}>
      <Outlet />
      <ToastRegion />
    </AriaRouterProvider>
  );
}

export const rotas: RouteObject[] = [
  {
    element: <RaizDoApp />,
    children: [
      { index: true, element: <Perguntar /> },
      { path: 'meus-remedios', element: <MeusRemedios /> },
      { path: 'sobre', element: <Sobre /> },
      { path: '*', element: <Navigate to="/" replace /> },
    ],
  },
];
```

`src/main.tsx`:

```tsx
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { createBrowserRouter, RouterProvider } from 'react-router';
import { rotas } from './App';
import { iniciarPreferencias } from './estado/preferencias';
import './estilos.css';

iniciarPreferencias();

const cliente = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});
const roteador = createBrowserRouter(rotas);

const raiz = document.getElementById('raiz');
if (!raiz) throw new Error('index.html sem o elemento #raiz');

createRoot(raiz).render(
  <StrictMode>
    <QueryClientProvider client={cliente}>
      <RouterProvider router={roteador} />
    </QueryClientProvider>
  </StrictMode>,
);
```

- [ ] **Passo 8: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck && pnpm lint`
Esperado: tudo passa. Se o teste de foco falhar porque o React Aria não navegou, confira se o `Link` do `InputDock` está dentro do `AriaRouterProvider` (está, pela `RaizDoApp`).

- [ ] **Passo 9: olhar no navegador**

```bash
pnpm --filter @bula-clara/web dev
```

Abra http://localhost:5173 com a API da tarefa 1.8 rodando. Esperado: a faixa de teste, o A+ funcionando (e guardado ao recarregar), a navegação levando a Meus remédios e Sobre. Compare o topo com `docs/telas/perguntar.png`.

- [ ] **Passo 10: commit**

```bash
git add apps/web/src
git commit -m "feat: moldura do app, rotas e faixa de teste (#36)"
```

### Tarefa 2.10: Playwright contra o build, com axe

**Arquivos:**
- Criar: `frontend/apps/web/playwright.config.ts`, `e2e/apoio.ts`, `e2e/moldura.spec.ts`
- Modificar: `frontend/.gitignore`

- [ ] **Passo 1: configuração**

`playwright.config.ts`:

```ts
import { defineConfig, devices } from '@playwright/test';

// As telas, contra o build servido pelo vite preview (o que vai para a pessoa), com o /api interceptado
// pelos cenários gravados. O fluxo contra a API de verdade fica em playwright.ponta-a-ponta.config.ts.
export default defineConfig({
  testDir: './e2e',
  testIgnore: 'ponta-a-ponta/**',
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: 'http://127.0.0.1:4173', locale: 'pt-BR' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } } }],
  webServer: {
    command: 'pnpm build && pnpm preview --host 127.0.0.1 --port 4173 --strictPort',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
  },
});
```

No `frontend/.gitignore`, acrescentar:

```
apps/web/test-results/
apps/web/playwright-report/
```

- [ ] **Passo 2: o apoio dos testes**

`e2e/apoio.ts`:

```ts
import AxeBuilder from '@axe-core/playwright';
import { expect, type Page, type Route } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export function cenario(nome: string): unknown {
  return JSON.parse(readFileSync(fileURLToPath(new URL(`./cenarios/${nome}.json`, import.meta.url)), 'utf-8'));
}

export interface Api {
  /** Cenário do /perguntar, ou uma função para respostas especiais (erro, demora). */
  perguntar?: string | ((rota: Route) => Promise<void>);
  /** Cenário do /saude. Padrão: "saude" (LLM mock e dados de exemplo, com a faixa de teste). */
  saude?: string;
}

/** Intercepta o /api com os cenários gravados. Nenhum teste de tela fala com a API de verdade. */
export async function usarApi(page: Page, { perguntar, saude = 'saude' }: Api = {}) {
  await page.route('**/api/saude', (rota) => rota.fulfill({ json: cenario(saude) }));
  await page.route('**/api/perguntar', async (rota) => {
    if (typeof perguntar === 'function') return perguntar(rota);
    if (perguntar) return rota.fulfill({ json: cenario(perguntar) });
    return rota.abort();
  });
}

/** As quatro situações de toda tela (regra 7). */
export const SITUACOES: { nome: string; preparar: (page: Page) => Promise<void> }[] = [
  { nome: 'texto em 100%', preparar: async () => undefined },
  {
    nome: 'texto em 140%',
    preparar: (page) => page.addInitScript(() => localStorage.setItem('bula-clara:escala', '140')),
  },
  {
    nome: 'alto contraste',
    preparar: (page) => page.addInitScript(() => localStorage.setItem('bula-clara:contraste', 'alto')),
  },
  { nome: '320px de largura', preparar: (page) => page.setViewportSize({ width: 320, height: 720 }) },
];

/** axe nas regras WCAG 2.2 AA e nenhuma rolagem lateral. */
export async function conferirAcessibilidade(page: Page) {
  const resultado = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(resultado.violations).toEqual([]);
  const rolaDeLado = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(rolaDeLado).toBe(false);
}
```

- [ ] **Passo 3: os testes da moldura**

`e2e/moldura.spec.ts`:

```ts
import { expect, test } from '@playwright/test';
import { conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

const TELAS = [
  { caminho: '/', titulo: 'Tire sua dúvida sobre um remédio' },
  { caminho: '/meus-remedios', titulo: 'Meus remédios' },
  { caminho: '/sobre', titulo: 'Sobre' },
];

for (const tela of TELAS) {
  for (const situacao of SITUACOES) {
    test(`${tela.caminho}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page);
      await page.goto(tela.caminho);
      await expect(page.getByRole('heading', { level: 1, name: tela.titulo })).toBeVisible();
      await expect(page.getByText('Versão de teste')).toBeVisible();
      await conferirAcessibilidade(page);
    });
  }
}

test('a faixa de teste some com LLM e bulas de verdade', async ({ page }) => {
  await page.route('**/api/saude', (rota) =>
    rota.fulfill({ json: { ok: true, llm: 'ollama:qwen2.5:1.5b', dados_de_exemplo: false, aviso_legal: 'x' } }),
  );
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText('Versão de teste')).toBeHidden();
});

test('o A+ fica guardado depois de recarregar', async ({ page }) => {
  await usarApi(page);
  await page.goto('/');
  await page.getByRole('button', { name: 'Aumentar o texto, agora em 100%' }).click();
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-escala', '120');
  await expect(page.getByRole('button', { name: 'Aumentar o texto, agora em 120%' })).toBeVisible();
});
```

- [ ] **Passo 4: rodar**

```bash
pnpm --filter @bula-clara/web exec playwright install chromium
pnpm --filter @bula-clara/web e2e
```

Esperado: todos passam. Uma violação do axe mostra a regra e o elemento: corrija no componente ou na tela, nunca desligue a regra.

- [ ] **Passo 5: commit**

```bash
git add apps/web/playwright.config.ts apps/web/e2e/apoio.ts apps/web/e2e/moldura.spec.ts .gitignore
git commit -m "test: Playwright com axe nas telas da moldura, contra o build (#36)"
```

### Tarefa 2.11: orçamento de JavaScript, job `web` no CI e README

**Arquivos:**
- Criar: `frontend/apps/web/scripts/orcamento.mjs`, `frontend/apps/web/README.md`
- Modificar: `.github/workflows/ci.yml`, `frontend/README.md`

- [ ] **Passo 1: o orçamento**

`scripts/orcamento.mjs`:

```js
// No máximo 150 KB de JavaScript inicial (gzip): o que o index.html carrega antes da primeira tela.
import { readFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';

const LIMITE = 150 * 1024;
const dist = new URL('../dist/', import.meta.url);
const html = readFileSync(new URL('index.html', dist), 'utf-8');
const arquivos = [...html.matchAll(/(?:src|href)="\/(assets\/[^"]+\.js)"/g)].map((m) => m[1]);
if (arquivos.length === 0) {
  console.error('Nenhum JavaScript no dist/index.html. Rode o build antes.');
  process.exit(1);
}
const total = arquivos.reduce((soma, arquivo) => soma + gzipSync(readFileSync(new URL(arquivo, dist))).length, 0);
console.log(`JavaScript inicial: ${(total / 1024).toFixed(1)} KB gzip (limite: ${LIMITE / 1024} KB)`);
if (total > LIMITE) process.exit(1);
```

Run: `pnpm --filter @bula-clara/web build && pnpm --filter @bula-clara/web orcamento`
Esperado: uma linha com o tamanho, abaixo de 150 KB.

- [ ] **Passo 2: o job `web`**

Em `.github/workflows/ci.yml`, depois do job `frontend`:

```yaml
  web:
    name: App web (lint, tipos, testes, build, Playwright com axe)
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4

      - uses: pnpm/action-setup@v6
        with:
          package_json_file: frontend/package.json

      - uses: actions/setup-node@v7
        with:
          node-version: 24
          cache: pnpm
          cache-dependency-path: frontend/pnpm-lock.yaml

      - name: Dependências
        run: pnpm install --frozen-lockfile

      - name: Chromium para o Playwright
        run: pnpm --filter @bula-clara/web exec playwright install --with-deps chromium

      - name: Tokens
        run: pnpm --filter @bula-clara/tokens build

      - name: Lint
        run: pnpm lint

      - name: Tipos
        run: pnpm --filter @bula-clara/web typecheck

      - name: Testes de unidade
        run: pnpm --filter @bula-clara/web test

      - name: Build
        run: pnpm --filter @bula-clara/web build

      - name: Orçamento de JavaScript
        run: pnpm --filter @bula-clara/web orcamento

      - name: Telas com axe (Playwright)
        run: pnpm --filter @bula-clara/web e2e
```

O ponta a ponta entra na tarefa 3.7.

- [ ] **Passo 3: os READMEs**

`frontend/apps/web/README.md`:

````md
# App web do Bula Clara

O app que a pessoa usa. A spec está em `docs/app-web.md`, e os componentes vêm de `@bula-clara/ui`.

## Rodar

São dois terminais, a partir da raiz do repositório.

**1. A API, com as bulas de exemplo** (não baixa modelo nenhum):

```bash
pip install -r requirements.txt   # ou só: fastapi uvicorn pydantic pypdf scikit-learn requests pillow pytesseract python-multipart
python scripts/dados_de_exemplo.py
BULA_DADOS=data/exemplo BULA_LLM=mock BULA_RECUPERADOR=tfidf uvicorn bula_clara.api:app --reload --port 8000
```

Para ver o funcionamento interno dos agentes (`DemoTrace`), acrescente `BULA_DEBUG=1`.

**2. O app:**

```bash
cd frontend
pnpm install
pnpm --filter @bula-clara/web dev    # http://localhost:5173
```

Enquanto a API usar o LLM `mock` ou as bulas de exemplo, toda tela mostra a faixa "Versão de teste". As respostas são de mentira.

Para respostas de verdade, troque as variáveis da API: bulas reais ingeridas (`BULA_DADOS` padrão) e `BULA_LLM=ollama` (ou `hf`).

## Testes

```bash
pnpm --filter @bula-clara/web test           # Vitest
pnpm --filter @bula-clara/web e2e            # telas com axe, contra o build, com respostas gravadas
pnpm --filter @bula-clara/web e2e:ponta-a-ponta   # o fluxo contra a API de verdade (sobe tudo sozinho)
```

As respostas gravadas ficam em `e2e/cenarios/` e são geradas pelo backend (`python scripts/gravar_cenarios.py`). Nunca edite à mão.

## Trabalhando numa tela nova

1. Leia as regras da seção "Regras que valem para todas as telas" da spec.
2. Monte a tela só com componentes de `@bula-clara/ui`, dentro da `Moldura`.
3. Teste a lógica no Vitest e a tela no Playwright, com o axe nas quatro situações de `e2e/apoio.ts`.
````

Em `frontend/README.md`, trocar a primeira frase por "Aqui ficam o design system e o app web. As specs estão em `docs/design-system.md` e `docs/app-web.md`." e acrescentar em Pacotes:

```md
- `apps/web` (`@bula-clara/web`): o app. Como rodar está no README dele.
```

- [ ] **Passo 4: commit**

```bash
git add apps/web/scripts apps/web/README.md README.md ../.github/workflows/ci.yml
git commit -m "ci: job do app web, com orçamento de JavaScript e Playwright (#36)"
```

### Portão da fase 2

- [ ] `pnpm lint && pnpm typecheck` em `frontend/` passam.
- [ ] `pnpm --filter @bula-clara/ui test` e `pnpm build-storybook` passam.
- [ ] `pnpm --filter @bula-clara/web test`, `build`, `orcamento` e `e2e` passam.
- [ ] `python -m pytest -q` continua passando.
- [ ] Com a API e o `pnpm dev` rodando, o app abre com a faixa de teste, e o A+ funciona.

---

# Fase 3: fluxo principal

Ao fim desta fase, a pessoa pergunta na tela inicial e vê a resposta, a emergência, o bloqueio, o "não consegui responder" ou o erro, tudo com os textos que vieram do backend.

### Tarefa 3.1: as respostas da sessão (`estado/respostas.ts`)

Cada pergunta ganha um id (que não leva nada da pergunta) e fica só na memória da página. A chamada e o cancelamento vivem aqui, e não na tela: o `StrictMode` monta e desmonta as telas duas vezes no `pnpm dev`, e um cancelamento no desmontar da tela mataria toda pergunta.

**Arquivos:**
- Criar: `frontend/apps/web/src/estado/respostas.ts`, `respostas.test.ts`
- Modificar: `frontend/apps/web/src/App.tsx`

- [ ] **Passo 1: escrever os testes que falham**

`respostas.test.ts`:

```ts
import { beforeEach, describe, expect, it, vi } from 'vitest';
import interacao from '../../e2e/cenarios/interacao.json';
import { simularApi } from '../test/simularApi';
import { cancelarPerguntaEmAndamento, esquecerTudo, fazerPergunta, lerPergunta, tentarDeNovo } from './respostas';

describe('respostas da sessão', () => {
  beforeEach(() => esquecerTudo());

  it('começa carregando e guarda a resposta quando chega', async () => {
    simularApi({ '/perguntar': interacao });
    const id = fazerPergunta('Posso tomar ibuprofeno com losartana?');
    expect(lerPergunta(id)).toEqual({ situacao: 'carregando', pergunta: 'Posso tomar ibuprofeno com losartana?' });
    await vi.waitFor(() => expect(lerPergunta(id)?.situacao).toBe('pronta'));
  });

  it('o id não leva nada da pergunta', () => {
    simularApi({ '/perguntar': interacao });
    expect(fazerPergunta('Posso tomar losartana?')).not.toMatch(/losartana/i);
  });

  it('manda a lista de remédios junto', async () => {
    sessionStorage.setItem('bula-clara:remedios', JSON.stringify(['Metformina']));
    const fetch = simularApi({ '/perguntar': interacao });
    fazerPergunta('Posso tomar ibuprofeno?');
    await vi.waitFor(() => expect(fetch).toHaveBeenCalled());
    const corpo = JSON.parse(String(fetch.mock.calls[0]?.[1]?.body));
    expect(corpo).toEqual({ pergunta: 'Posso tomar ibuprofeno?', medicamentos_em_uso: ['Metformina'] });
  });

  it('outra pergunta cancela a que estava em andamento', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const primeira = fazerPergunta('Primeira?');
    fazerPergunta('Segunda?');
    expect(lerPergunta(primeira)?.situacao).toBe('cancelada');
  });

  it('cancelar marca a pergunta como cancelada', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const id = fazerPergunta('Demorada?');
    cancelarPerguntaEmAndamento();
    expect(lerPergunta(id)?.situacao).toBe('cancelada');
  });

  it('erro da API vira estado de erro, com o tipo', async () => {
    simularApi({ '/perguntar': new TypeError('Failed to fetch') });
    const id = fazerPergunta('Qualquer?');
    await vi.waitFor(() => expect(lerPergunta(id)).toMatchObject({ situacao: 'erro', erro: 'rede' }));
  });

  it('resposta fora do contrato vira erro de formato', async () => {
    simularApi({ '/perguntar': { tipo: 'resposta', frase_resposta: 'sem o resto' } });
    const id = fazerPergunta('Qualquer?');
    await vi.waitFor(() => expect(lerPergunta(id)).toMatchObject({ situacao: 'erro', erro: 'formato' }));
  });

  it('tentar de novo faz a mesma pergunta com outro id', () => {
    simularApi({ '/perguntar': () => new Promise<Response>(() => undefined) });
    const id = fazerPergunta('De novo?');
    const novo = tentarDeNovo(id);
    expect(novo).not.toBe(id);
    expect(lerPergunta(novo ?? '')?.pergunta).toBe('De novo?');
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/estado/respostas`
Esperado: FAIL.

- [ ] **Passo 3: implementar**

`respostas.ts`:

```ts
// As respostas da sessão, só na memória da página (regra 5). A navegação leva só o id.
import { useSyncExternalStore } from 'react';
import { ErroDoCliente, foiCancelada, perguntar, type Resposta, type TipoDeErro } from '../dados';
import { lerListaDeRemedios } from './listaDeRemedios';

export type EstadoDaPergunta =
  | { situacao: 'carregando'; pergunta: string }
  | { situacao: 'pronta'; pergunta: string; resposta: Resposta }
  | { situacao: 'erro'; pergunta: string; erro: TipoDeErro }
  | { situacao: 'cancelada'; pergunta: string };

const perguntas = new Map<string, EstadoDaPergunta>();
const ouvintes = new Set<() => void>();
let emAndamento: { id: string; controle: AbortController } | null = null;
let contador = 0;

function guardar(id: string, estado: EstadoDaPergunta) {
  perguntas.set(id, estado);
  ouvintes.forEach((ouvinte) => ouvinte());
}

export function cancelarPerguntaEmAndamento() {
  if (!emAndamento) return;
  const { id, controle } = emAndamento;
  emAndamento = null;
  controle.abort();
  const atual = perguntas.get(id);
  if (atual?.situacao === 'carregando') guardar(id, { situacao: 'cancelada', pergunta: atual.pergunta });
}

/** Começa a pergunta e devolve o id. A anterior, se ainda estiver carregando, é cancelada. */
export function fazerPergunta(pergunta: string): string {
  cancelarPerguntaEmAndamento();
  contador += 1;
  const id = `pergunta-${contador}`;
  const controle = new AbortController();
  emAndamento = { id, controle };
  guardar(id, { situacao: 'carregando', pergunta });
  perguntar({ pergunta, medicamentos_em_uso: lerListaDeRemedios() }, controle.signal)
    .then((resposta) => guardar(id, { situacao: 'pronta', pergunta, resposta }))
    .catch((erro: unknown) => {
      if (foiCancelada(erro)) return;
      // Qualquer erro inesperado conta como "fora do formato": a tela nunca mostra meia resposta.
      guardar(id, { situacao: 'erro', pergunta, erro: erro instanceof ErroDoCliente ? erro.tipo : 'formato' });
    })
    .finally(() => {
      if (emAndamento?.id === id) emAndamento = null;
    });
  return id;
}

export function tentarDeNovo(id: string): string | null {
  const atual = perguntas.get(id);
  return atual ? fazerPergunta(atual.pergunta) : null;
}

export function lerPergunta(id: string | undefined): EstadoDaPergunta | undefined {
  return id === undefined ? undefined : perguntas.get(id);
}

function assinar(ouvinte: () => void) {
  ouvintes.add(ouvinte);
  return () => ouvintes.delete(ouvinte);
}

export function usePergunta(id: string | undefined): EstadoDaPergunta | undefined {
  return useSyncExternalStore(assinar, () => lerPergunta(id));
}

/** Só para os testes. */
export function esquecerTudo() {
  cancelarPerguntaEmAndamento();
  perguntas.clear();
}
```

- [ ] **Passo 4: sair de `/resposta` cancela**

Em `src/App.tsx`, importar `cancelarPerguntaEmAndamento` de `./estado/respostas` e acrescentar, ao lado do `useFocoAoNavegar`:

```tsx
/** Saiu de /resposta com uma pergunta em andamento: ela é cancelada. */
function useCancelarAoSairDaResposta() {
  const { pathname } = useLocation();
  useEffect(() => {
    if (pathname !== '/resposta') cancelarPerguntaEmAndamento();
  }, [pathname]);
}
```

E chamar `useCancelarAoSairDaResposta();` na `RaizDoApp`, logo depois de `useFocoAoNavegar();`.

- [ ] **Passo 5: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck`
Esperado: tudo passa.

- [ ] **Passo 6: commit**

```bash
git add apps/web/src/estado apps/web/src/App.tsx
git commit -m "feat: respostas da sessão em memória, com cancelamento (#36)"
```

### Tarefa 3.2: a tela Perguntar completa

Os exemplos são os da página Textos da interface. Os botões "Fotografar a caixa" e "Perguntar falando" e o atalho de Meus remédios entram com a #24 e com a tela de Meus remédios.

**Arquivos:**
- Modificar: `frontend/apps/web/src/rotas/Perguntar/Perguntar.tsx`
- Criar: `frontend/apps/web/src/rotas/Perguntar/Perguntar.test.tsx`

- [ ] **Passo 1: escrever os testes que falham**

`Perguntar.test.tsx`:

```tsx
import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import { esquecerTudo, lerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';

describe('Perguntar', () => {
  beforeEach(() => {
    esquecerTudo();
    simularApi({ '/saude': saude, '/perguntar': interacao });
  });

  it('mostra o título, a explicação e os exemplos', () => {
    renderizar('/');
    expect(screen.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Posso dobrar a dose da losartana?' })).toBeInTheDocument();
  });

  it('sem câmera e microfone até a #24', () => {
    renderizar('/');
    expect(screen.queryByRole('button', { name: 'Fotografar a caixa' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Perguntar falando' })).not.toBeInTheDocument();
  });

  it('o exemplo vai para a API como qualquer pergunta e abre a resposta', async () => {
    const { roteador } = renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }));
    expect(roteador.state.location.pathname).toBe('/resposta');
    const { id } = roteador.state.location.state as { id: string };
    expect(lerPergunta(id)?.pergunta).toBe('Posso dobrar a dose da losartana?');
  });

  it('a pergunta digitada também', async () => {
    const { roteador } = renderizar('/');
    await userEvent.type(screen.getByRole('textbox', { name: 'Sua pergunta' }), 'Para que serve a losartana?{Enter}');
    expect(roteador.state.location.pathname).toBe('/resposta');
  });

  it('nenhum nome de remédio vai para a URL', async () => {
    const { roteador } = renderizar('/');
    await userEvent.click(screen.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }));
    expect(roteador.state.location.pathname + roteador.state.location.search).toBe('/resposta');
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/rotas/Perguntar`
Esperado: FAIL (sem exemplos, sem caixa, e a rota `/resposta` ainda não existe).

- [ ] **Passo 3: implementar**

`Perguntar.tsx`:

```tsx
import { Heading, SuggestionChip, Text } from '@bula-clara/ui';
import { useNavigate } from 'react-router';
import { fazerPergunta } from '../../estado/respostas';
import { Moldura } from '../../moldura/Moldura';

// Os exemplos da página Textos da interface. O segundo mostra, de propósito, como o Bula Clara recusa
// um pedido de mudança de dose. O app não adivinha o risco: o exemplo vai para a API como qualquer pergunta.
const EXEMPLOS = ['Posso tomar ibuprofeno com losartana?', 'Posso dobrar a dose da losartana?'];

export function usePerguntarAgora() {
  const navigate = useNavigate();
  return (pergunta: string) => navigate('/resposta', { state: { id: fazerPergunta(pergunta) } });
}

export function Perguntar() {
  const perguntarAgora = usePerguntarAgora();
  return (
    <Moldura titulo="Perguntar" rodape={{ destino: 'perguntar', onPerguntar: perguntarAgora }}>
      <Heading nivel={1}>Tire sua dúvida sobre um remédio</Heading>
      <Text>Eu explico a bula oficial da ANVISA com palavras simples.</Text>
      <div className="flex flex-col gap-2">
        <Text variante="apoio">Ou toque num exemplo</Text>
        <div className="flex flex-col items-start gap-2">
          {EXEMPLOS.map((exemplo) => (
            <SuggestionChip key={exemplo} onPress={() => perguntarAgora(exemplo)}>
              {exemplo}
            </SuggestionChip>
          ))}
        </div>
      </div>
    </Moldura>
  );
}
```

E em `src/App.tsx`, nas rotas, uma rota provisória para `/resposta`, que a tarefa 3.3 troca:

```tsx
      { path: 'resposta', element: <div /> },
```

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm lint`
Esperado: tudo passa.

- [ ] **Passo 5: commit**

```bash
git add apps/web/src
git commit -m "feat: tela Perguntar com exemplos e caixa de pergunta (#36)"
```

### Tarefa 3.3: a tela Resposta, por `tipo`

A tela decide pelo `tipo` (nunca pela `categoria_risco` sozinha) e não escreve nenhum texto de segurança: título, mensagem, contatos e aviso legal vêm do backend (regra 4).

**Arquivos:**
- Criar: `frontend/apps/web/src/rotas/Resposta/Resposta.tsx`, `Carregando.tsx`, `Emergencia.tsx`, `Bloqueio.tsx`, `SemResposta.tsx`, `ErroDaPergunta.tsx`, `SuaPergunta.tsx`, `Resposta.test.tsx`
- Modificar: `frontend/apps/web/src/App.tsx`

- [ ] **Passo 1: escrever os testes que falham**

`Resposta.test.tsx`:

```tsx
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import bloqueioDose from '../../../e2e/cenarios/bloqueio-dose.json';
import autolesao from '../../../e2e/cenarios/emergencia-autolesao.json';
import intoxicacao from '../../../e2e/cenarios/emergencia-intoxicacao.json';
import foraDaBase from '../../../e2e/cenarios/fora-da-base.json';
import interacao from '../../../e2e/cenarios/interacao.json';
import saude from '../../../e2e/cenarios/saude.json';
import semInformacao from '../../../e2e/cenarios/sem-informacao.json';
import { esquecerTudo, fazerPergunta } from '../../estado/respostas';
import { renderizar } from '../../test/renderizar';
import { simularApi } from '../../test/simularApi';

function abrirResposta(cenario: unknown, pergunta = 'Uma pergunta?') {
  simularApi({ '/saude': saude, '/perguntar': cenario });
  const id = fazerPergunta(pergunta);
  return renderizar('/resposta', { id });
}

describe('Resposta', () => {
  beforeEach(() => esquecerTudo());

  it('sem id (página recarregada), volta para o início sem mensagem', async () => {
    simularApi({ '/saude': saude });
    const { roteador } = renderizar('/resposta');
    await waitFor(() => expect(roteador.state.location.pathname).toBe('/'));
  });

  it('enquanto carrega, mostra a pergunta e a etapa', () => {
    simularApi({ '/saude': saude, '/perguntar': () => new Promise<Response>(() => undefined) });
    renderizar('/resposta', { id: fazerPergunta('Posso tomar ibuprofeno com losartana?') });
    expect(screen.getByText('“Posso tomar ibuprofeno com losartana?”')).toBeInTheDocument();
    expect(screen.getByText('Identificando os remédios…')).toBeInTheDocument();
  });

  it('quando chega, o foco vai para a frase-resposta', async () => {
    abrirResposta(interacao);
    const frase = await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta });
    await waitFor(() => expect(frase).toHaveFocus());
    expect(screen.queryByText(/Identificando|Lendo a bula|Checando|Conferindo/)).not.toBeInTheDocument();
  });

  it('emergência: o cartão no lugar da resposta, sem a faixa e sem a caixa', async () => {
    abrirResposta(intoxicacao);
    expect(await screen.findByRole('heading', { level: 1, name: intoxicacao.titulo })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Emergência? Ligue 192' })).not.toBeInTheDocument();
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    expect(screen.getByText(intoxicacao.aviso_legal)).toBeInTheDocument();
  });

  it('autolesão: os contatos na ordem do backend, sem reordenar', async () => {
    abrirResposta(autolesao);
    await screen.findByRole('heading', { level: 1, name: autolesao.titulo });
    const ligar = screen.getAllByRole('link').filter((link) => link.getAttribute('href')?.startsWith('tel:'));
    expect(ligar.slice(0, 3).map((link) => link.getAttribute('href'))).toEqual(['tel:188', 'tel:192', 'tel:08007226001']);
    expect(screen.queryByText('Enquanto espera')).not.toBeInTheDocument();
  });

  it('bloqueio: o aviso no lugar da resposta, com "Fazer outra pergunta"', async () => {
    const { roteador } = abrirResposta(bloqueioDose, 'Posso dobrar a dose da losartana?');
    expect(await screen.findByRole('heading', { level: 1, name: bloqueioDose.titulo })).toBeInTheDocument();
    expect(screen.getByText(bloqueioDose.mensagem)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Fazer outra pergunta' }));
    expect(roteador.state.location.pathname).toBe('/');
  });

  it('remédio fora da base: o título e a explicação do backend', async () => {
    abrirResposta(foraDaBase);
    expect(await screen.findByRole('heading', { level: 1, name: foraDaBase.titulo })).toBeInTheDocument();
    expect(screen.getByText(foraDaBase.mensagem)).toBeInTheDocument();
  });

  it('sem informação na bula: a mensagem do backend vira o título', async () => {
    abrirResposta(semInformacao);
    expect(await screen.findByRole('heading', { level: 1, name: semInformacao.mensagem })).toBeInTheDocument();
  });

  it('API fora do ar: o erro com "Tentar de novo"', async () => {
    simularApi({ '/saude': saude, '/perguntar': new TypeError('Failed to fetch') });
    renderizar('/resposta', { id: fazerPergunta('Qualquer?') });
    expect(await screen.findByText('Não consegui falar com o Bula Clara agora')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Tentar de novo' })).toBeInTheDocument();
  });

  it('resposta fora do formato: o erro, com o aviso legal do /saude e nada pela metade', async () => {
    simularApi({ '/saude': saude, '/perguntar': { tipo: 'emergencia', titulo: 'pela metade' } });
    renderizar('/resposta', { id: fazerPergunta('Qualquer?') });
    expect(await screen.findByText('Não consegui montar a resposta com segurança')).toBeInTheDocument();
    expect(screen.queryByText('pela metade')).not.toBeInTheDocument();
    expect(await screen.findByText(saude.aviso_legal)).toBeInTheDocument();
  });

  it('voltar mostra a resposta anterior, que continua na memória', async () => {
    const { roteador } = abrirResposta(interacao);
    await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta });
    simularApi({ '/saude': saude, '/perguntar': bloqueioDose });
    await userEvent.type(screen.getByRole('textbox', { name: 'Outra pergunta' }), 'Posso dobrar a dose?{Enter}');
    await screen.findByRole('heading', { level: 1, name: bloqueioDose.titulo });
    await roteador.navigate(-1);
    expect(await screen.findByRole('heading', { level: 1, name: interacao.frase_resposta })).toBeInTheDocument();
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/rotas/Resposta`
Esperado: FAIL.

- [ ] **Passo 3: as partes pequenas**

`SuaPergunta.tsx` (o bloco "Sua pergunta" de emergência e bloqueio, como no canvas):

```tsx
import { Text } from '@bula-clara/ui';

export function SuaPergunta({ pergunta }: { pergunta: string }) {
  return (
    <div className="flex flex-col gap-1">
      <Text variante="rotulo">Sua pergunta</Text>
      <Text>“{pergunta}”</Text>
    </div>
  );
}
```

`Carregando.tsx`:

```tsx
import { useEffect, useState } from 'react';

// As etapas da página Textos da interface. Mudam com o tempo; a resposta pode levar mais de 10 segundos.
const ETAPAS = ['Identificando os remédios…', 'Lendo a bula…', 'Checando interações…', 'Conferindo a segurança…'];
const INTERVALO_MS = 2500;

/**
 * A etapa atual enquanto `carregando`; vazio quando não há nada carregando. `chave` é o id da pergunta:
 * cada pergunta nova começa da primeira etapa, sem setState dentro do efeito (regra do react-hooks 7).
 */
export function useEtapaDoCarregamento(carregando: boolean, chave: string | undefined): string {
  const [contagem, setContagem] = useState({ chave, etapa: 0 });
  useEffect(() => {
    if (!carregando) return;
    const relogio = setInterval(
      () =>
        setContagem((atual) => ({
          chave,
          etapa: atual.chave === chave ? Math.min(atual.etapa + 1, ETAPAS.length - 1) : 1,
        })),
      INTERVALO_MS,
    );
    return () => clearInterval(relogio);
  }, [carregando, chave]);
  const etapa = contagem.chave === chave ? contagem.etapa : 0;
  return carregando ? (ETAPAS[etapa] ?? '') : '';
}
```

`Emergencia.tsx`:

```tsx
import { DisclaimerFooter, EmergencyCard } from '@bula-clara/ui';
import type { RespostaEmergencia } from '../../dados';
import { SuaPergunta } from './SuaPergunta';

/** A resposta inteira vira o cartão. Nenhum texto aqui é da interface, além do "Ligar" do cartão. */
export function Emergencia({ pergunta, resposta }: { pergunta: string; resposta: RespostaEmergencia }) {
  return (
    <>
      <SuaPergunta pergunta={pergunta} />
      <EmergencyCard
        titulo={resposta.titulo}
        mensagem={resposta.mensagem}
        contatos={resposta.contatos}
        enquantoEspera={resposta.enquanto_espera}
        nivelTitulo={1}
      />
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
```

`Bloqueio.tsx`:

```tsx
import { DisclaimerFooter, SafetyNotice } from '@bula-clara/ui';
import { useNavigate } from 'react-router';
import type { RespostaBloqueio } from '../../dados';
import { SuaPergunta } from './SuaPergunta';

export function Bloqueio({ pergunta, resposta }: { pergunta: string; resposta: RespostaBloqueio }) {
  const navigate = useNavigate();
  return (
    <>
      <SuaPergunta pergunta={pergunta} />
      <SafetyNotice
        titulo={resposta.titulo}
        mensagem={resposta.mensagem}
        nivelTitulo={1}
        acao={{ rotulo: 'Fazer outra pergunta', onPress: () => navigate('/') }}
      />
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
```

`SemResposta.tsx`:

```tsx
import { AnswerHeadline, DisclaimerFooter, Text } from '@bula-clara/ui';
import type { RespostaSemResposta } from '../../dados';

/** Remédio fora da base ou bula sem a informação. Título e explicação vêm do backend. */
export function SemResposta({ pergunta, resposta }: { pergunta: string; resposta: RespostaSemResposta }) {
  return (
    <>
      <AnswerHeadline pergunta={pergunta} nivel={1}>
        {resposta.titulo ?? resposta.mensagem}
      </AnswerHeadline>
      {resposta.titulo ? <Text>{resposta.mensagem}</Text> : null}
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </>
  );
}
```

O botão "Fotografar a caixa" da página Padrões/Erros entra com a #24.

`ErroDaPergunta.tsx`:

```tsx
import { ArrowClockwise } from '@phosphor-icons/react';
import { Alert, Button, DisclaimerFooter } from '@bula-clara/ui';
import { useSaude, type TipoDeErro } from '../../dados';

/** Os erros da página Padrões/Erros. A faixa de emergência continua na tela nos dois. */
export function ErroDaPergunta({ erro, onTentarDeNovo }: { erro: TipoDeErro; onTentarDeNovo: () => void }) {
  const { data: saude } = useSaude();
  if (erro === 'rede') {
    return (
      <>
        <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Não consegui falar com o Bula Clara agora">
          Tente de novo em alguns minutos. Se a dúvida não pode esperar, fale com o farmacêutico.
        </Alert>
        <div>
          <Button variante="secundaria" icone={ArrowClockwise} onPress={onTentarDeNovo}>
            Tentar de novo
          </Button>
        </div>
      </>
    );
  }
  // Fora do formato: nenhum aviso de segurança pela metade. O aviso legal vem do /saude, nunca da interface.
  return (
    <>
      <Alert tom="info" anunciar="polite" nivelTitulo={2} titulo="Não consegui montar a resposta com segurança">
        O farmacêutico pode te ajudar.
      </Alert>
      {saude ? <DisclaimerFooter>{saude.aviso_legal}</DisclaimerFooter> : null}
    </>
  );
}
```

- [ ] **Passo 4: a tela**

`Resposta.tsx` (o `BlocoDaResposta` da resposta normal vem na tarefa 3.4; até lá, use só a frase):

```tsx
import { LoadingStatus } from '@bula-clara/ui';
import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router';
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
  useEffect(() => {
    if (estado?.situacao === 'pronta' || estado?.situacao === 'erro') focarTituloPrincipal();
  }, [estado?.situacao, id]);

  if (sumiu) return null;

  const caixa: MolduraProps['rodape'] = { destino: 'perguntar', onPerguntar: perguntarAgora, rotuloCampo: 'Outra pergunta' };
  let moldura: Omit<MolduraProps, 'children' | 'titulo'> = { rodape: { destino: 'perguntar' } };
  let conteudo = <SuaPergunta pergunta={estado.pergunta} />;

  if (estado.situacao === 'erro') {
    moldura = { rodape: caixa };
    conteudo = (
      <ErroDaPergunta
        erro={estado.erro}
        onTentarDeNovo={() => navigate('/resposta', { replace: true, state: { id: tentarDeNovo(id ?? '') } })}
      />
    );
  } else if (estado.situacao === 'pronta') {
    const { resposta } = estado;
    if (resposta.tipo === 'emergencia') {
      moldura = { topo: 'so-texto', faixaDeEmergencia: false, rodape: null };
      conteudo = <Emergencia pergunta={estado.pergunta} resposta={resposta} />;
    } else if (resposta.tipo === 'bloqueio') {
      moldura = { rodape: null };
      conteudo = <Bloqueio pergunta={estado.pergunta} resposta={resposta} />;
    } else if (resposta.tipo === 'sem_resposta') {
      moldura = { rodape: caixa };
      conteudo = <SemResposta pergunta={estado.pergunta} resposta={resposta} />;
    } else {
      moldura = { rodape: caixa };
      conteudo = <BlocoDaResposta pergunta={estado.pergunta} resposta={resposta} onPerguntar={perguntarAgora} />;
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
```

Crie já um `BlocoDaResposta.tsx` provisório, que a tarefa 3.4 completa:

```tsx
import { AnswerHeadline } from '@bula-clara/ui';
import type { RespostaNormal } from '../../dados';

export interface BlocoDaRespostaProps {
  pergunta: string;
  resposta: RespostaNormal;
  onPerguntar: (pergunta: string) => void;
}

export function BlocoDaResposta({ pergunta, resposta }: BlocoDaRespostaProps) {
  return (
    <AnswerHeadline pergunta={pergunta} nivel={1}>
      {resposta.frase_resposta}
    </AnswerHeadline>
  );
}
```

Em `src/App.tsx`, trocar a rota provisória por `{ path: 'resposta', element: <Resposta /> },` (com o import de `./rotas/Resposta/Resposta`).

- [ ] **Passo 5: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck && pnpm lint`
Esperado: tudo passa. Se o teste de "voltar" falhar porque a caixa ainda está carregando, confira se a pergunta nova usou o `simularApi` trocado antes do `type` (o `fetch` é lido na hora da chamada).

- [ ] **Passo 6: commit**

```bash
git add apps/web/src
git commit -m "feat: tela Resposta com emergência, bloqueio, sem resposta e erros (#36)"
```

### Tarefa 3.4: o bloco da resposta normal

As camadas e a ordem da página Padrões/Bloco de resposta, sem os chips de seção (`SourceChip`), que entram junto com a tela da Ficha. Todo texto que vem da API é texto do React, nunca HTML (regra 8).

**Arquivos:**
- Modificar: `frontend/apps/web/src/rotas/Resposta/BlocoDaResposta.tsx`
- Criar: `frontend/apps/web/src/rotas/Resposta/BlocoDaResposta.test.tsx`

- [ ] **Passo 1: escrever os testes que falham**

`BlocoDaResposta.test.tsx`:

```tsx
import { render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import aviso from '../../../e2e/cenarios/aviso-de-dose.json';
import comData from '../../../e2e/cenarios/com-data.json';
import interacao from '../../../e2e/cenarios/interacao.json';
import variasInteracoes from '../../../e2e/cenarios/varias-interacoes.json';
import { esquemaResposta, type RespostaNormal } from '../../dados';
import { BlocoDaResposta } from './BlocoDaResposta';

function normal(cenario: unknown): RespostaNormal {
  const r = esquemaResposta.parse(cenario);
  if (r.tipo !== 'resposta') throw new Error('cenário não é resposta normal');
  return r;
}

function montar(resposta: RespostaNormal) {
  render(<BlocoDaResposta pergunta="Posso tomar ibuprofeno com losartana?" resposta={resposta} onPerguntar={vi.fn()} />);
}

describe('BlocoDaResposta', () => {
  afterEach(() => vi.unstubAllEnvs());

  it('as camadas aparecem na ordem da página Padrões', () => {
    montar(normal(interacao));
    const ordem = [
      screen.getByText('Sua pergunta'),
      screen.getByRole('heading', { level: 1 }),
      screen.getAllByRole('heading', { level: 2 })[0],
      screen.getByText(/Bula oficial ANVISA/),
      screen.getByText('Perguntar mais'),
      screen.getByText(interacao.aviso_legal),
    ];
    for (let i = 1; i < ordem.length; i++) {
      const antes = ordem[i - 1] as Node;
      expect(antes.compareDocumentPosition(ordem[i] as Node) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    }
  });

  it('a interação usa o título do nível certo, com a frase da bula', () => {
    montar(normal(interacao));
    expect(screen.getByRole('heading', { name: /a bula pede cuidado com essa combinação/ })).toBeInTheDocument();
    expect(screen.getByText(interacao.interacoes[0]?.evidencia?.frase ?? '', { exact: false })).toBeInTheDocument();
  });

  it('várias interações: as com frase primeiro, a "não fala" por último', () => {
    montar(normal(variasInteracoes));
    const titulos = screen.getAllByRole('heading', { level: 2 }).map((h) => h.textContent ?? '');
    const indice = (trecho: string) => titulos.findIndex((t) => t.includes(trecho));
    expect(indice('não usar junto')).toBeGreaterThanOrEqual(0);
    expect(indice('não fala dessa combinação')).toBeGreaterThan(indice('pede cuidado'));
  });

  it('os avisos ficam logo abaixo da frase-resposta', () => {
    const r = normal(aviso);
    montar(r);
    const avisoNaTela = screen.getByText(r.avisos[0] ?? '');
    const frase = screen.getByRole('heading', { level: 1 });
    expect(frase.compareDocumentPosition(avisoNaTela) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('o selo mostra a data quando a bula tem', () => {
    montar(normal(comData));
    expect(screen.getByText(/versão de 03\/2025/)).toBeInTheDocument();
  });

  it('texto da API com HTML aparece escrito, não roda', () => {
    const r = normal(interacao);
    montar({ ...r, explicacao: '<img src=x onerror="alert(1)"> <script>alert(1)</script>' });
    expect(screen.getByText(/<script>alert\(1\)<\/script>/)).toBeInTheDocument();
    expect(document.querySelector('img[src="x"]')).toBeNull();
  });

  it('o modo demonstração só aparece no pnpm dev e quando a API manda o trace', () => {
    const r = { ...normal(interacao), trace: { etapas: [{ agente: 'seguranca_pre', duracao_ms: 1 }] } };
    vi.stubEnv('DEV', false);
    montar(r);
    expect(screen.queryByText('Modo demonstração: o que os agentes fizeram')).not.toBeInTheDocument();
  });

  it('sem trace, nada de modo demonstração, mesmo no dev', () => {
    montar(normal(interacao));
    expect(screen.queryByText('Modo demonstração: o que os agentes fizeram')).not.toBeInTheDocument();
  });

  it('nenhuma sugestão de "Perguntar mais" fala de dose', () => {
    montar(normal(interacao));
    const sugestoes = screen.getAllByRole('button').map((b) => b.textContent ?? '');
    expect(sugestoes.some((s) => /dose|dobrar|parar|trocar/i.test(s))).toBe(false);
  });
});
```

- [ ] **Passo 2: rodar e ver falhar**

Run: `pnpm --filter @bula-clara/web test src/rotas/Resposta/BlocoDaResposta`
Esperado: FAIL (o bloco provisório só tem a frase).

- [ ] **Passo 3: implementar**

`BlocoDaResposta.tsx`:

```tsx
import {
  Alert,
  AnswerHeadline,
  DemoTrace,
  DisclaimerFooter,
  InteractionCallout,
  ListenButton,
  Prose,
  ProvenanceSeal,
  ReasoningSteps,
  SuggestionChip,
  sugestoesDePerguntarMais,
  Text,
} from '@bula-clara/ui';
import type { RespostaNormal } from '../../dados';

export interface BlocoDaRespostaProps {
  pergunta: string;
  resposta: RespostaNormal;
  onPerguntar: (pergunta: string) => void;
}

function semCitacoes(texto: string) {
  return texto.replace(/\s*\[\d+\]/g, '');
}

/**
 * A resposta normal, nas camadas da página Padrões/Bloco de resposta. Todo texto vem da API e entra
 * como texto do React (regra 8). Os chips de seção (SourceChip) entram com a tela da Ficha.
 */
export function BlocoDaResposta({ pergunta, resposta, onPerguntar }: BlocoDaRespostaProps) {
  const principal = resposta.medicamentos[0];
  const sugestoes = principal
    ? sugestoesDePerguntarMais({ remedio: { nome: principal }, outros: resposta.considerados_da_lista, pergunta })
    : [];
  // O funcionamento interno só aparece no pnpm dev, mesmo que a API mande o trace por engano.
  const trace = import.meta.env.DEV ? resposta.trace : undefined;

  return (
    // <article>: cada resposta é um bloco completo (ver o comentário na página Padrões).
    <article className="flex max-w-medida flex-col gap-6">
      <AnswerHeadline pergunta={pergunta} consideradosTambem={resposta.considerados_da_lista} nivel={1}>
        {resposta.frase_resposta}
      </AnswerHeadline>
      {resposta.avisos.map((aviso) => (
        <Alert key={aviso} tom="cuidado" nivelTitulo={2} titulo={aviso} />
      ))}
      <ListenButton texto={semCitacoes([resposta.frase_resposta, resposta.explicacao].filter(Boolean).join(' '))} />
      {resposta.interacoes.length > 0 ? (
        <div className="flex flex-col gap-3">
          {resposta.interacoes.map((interacao) =>
            interacao.secao === null ? (
              <InteractionCallout key={interacao.remedios.join('+')} remedios={interacao.remedios} secao={null} nivelTitulo={2} />
            ) : (
              <InteractionCallout
                key={interacao.remedios.join('+')}
                remedios={interacao.remedios}
                secao={interacao.secao}
                evidencia={interacao.evidencia}
                nivelTitulo={2}
              />
            ),
          )}
        </div>
      ) : null}
      {resposta.explicacao ? (
        <Prose>
          <p>{resposta.explicacao}</p>
        </Prose>
      ) : null}
      {resposta.bulas.length > 0 ? (
        <ProvenanceSeal bulas={resposta.bulas.map((bula) => ({ remedio: bula.medicamento, versao: bula.versao }))} />
      ) : null}
      {resposta.passos.length > 0 ? <ReasoningSteps passos={resposta.passos} nivelTitulo={2} /> : null}
      {trace ? (
        <DemoTrace
          etapas={trace.etapas.map((etapa) => ({ agente: etapa.agente, duracaoMs: etapa.duracao_ms, detalhe: etapa.detalhe }))}
          trechos={trace.trechos}
          ocr={trace.ocr}
        />
      ) : null}
      {sugestoes.length > 0 ? (
        <div className="flex flex-col gap-2">
          <Text variante="rotulo">Perguntar mais</Text>
          <div className="flex flex-wrap gap-2">
            {sugestoes.map((sugestao) => (
              <SuggestionChip key={sugestao} onPress={() => onPerguntar(sugestao)}>
                {sugestao}
              </SuggestionChip>
            ))}
          </div>
        </div>
      ) : null}
      <DisclaimerFooter>{resposta.aviso_legal}</DisclaimerFooter>
    </article>
  );
}
```

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/web test && pnpm --filter @bula-clara/web typecheck && pnpm lint`
Esperado: tudo passa. Se o teste de ordem falhar no `ProvenanceSeal`, confira o texto real do selo (`Bula oficial ANVISA`) na página Textos da interface e ajuste a busca do teste, não o componente.

- [ ] **Passo 5: olhar no navegador**

Com a API (tarefa 1.8) e o `pnpm dev` rodando, pergunte "Posso tomar ibuprofeno com losartana?" e compare com `docs/telas/resposta.png`. Depois "Tomei a cartela toda de paracetamol" (compare com `docs/telas/emergencia.png`) e "Posso dobrar a dose da losartana?" (com `docs/telas/bloqueio.png`). Rode a API com `BULA_DEBUG=1` e confira que o modo demonstração aparece no fim da resposta.

- [ ] **Passo 6: commit**

```bash
git add apps/web/src/rotas/Resposta
git commit -m "feat: bloco da resposta com interações, avisos, selo, passos e Perguntar mais (#36)"
```

### Tarefa 3.5: o design system acompanha o app

Três ajustes que a spec pede: o exemplo de aviso na página Padrões/Bloco de resposta (regra 1, para os `avisos`), o texto do modo demonstração (a página fala em `?demo=1`, mas o app liga pelo `trace` no `pnpm dev`) e o exemplo de autolesão com os três contatos.

**Arquivos:**
- Modificar: `frontend/packages/ui/src/docs/5-padroes/1-BlocoDeResposta.stories.tsx`, `1-BlocoDeResposta.mdx`
- Modificar: `frontend/packages/ui/src/components/EmergencyCard/exemplos.ts` (e os testes que contam os contatos da autolesão)

- [ ] **Passo 1: o exemplo com aviso**

Em `1-BlocoDeResposta.stories.tsx`, importar o `Alert` (`import { Alert } from '../../components/Alert';`), acrescentar a prop `aviso?: string` em `BlocoDeRespostaProps` e, no `BlocoDeResposta`, logo depois do `AnswerHeadline`:

```tsx
      {/* 2b: os avisos do backend (dose que não está na bula, afirmação não encontrada), logo abaixo da frase */}
      {aviso ? <Alert tom="cuidado" nivelTitulo={3} titulo={aviso} /> : null}
```

(com `aviso` vindo das props). E uma story nova:

```tsx
export const ComAviso: Story = {
  name: 'Com aviso do backend',
  args: {
    aviso: 'Alguns valores da resposta não foram confirmados na bula (900 mg). Confira na bula ou com o farmacêutico.',
  },
  play: async ({ canvas }) => {
    const titulo = canvas.getByRole('heading', { name: frase });
    const aviso = canvas.getByRole('heading', { name: /não foram confirmados na bula/ });
    await expect(titulo.compareDocumentPosition(aviso) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  },
};
```

Em `1-BlocoDeResposta.mdx`, na lista das camadas, depois do item 2:

```mdx
2b. Os avisos do backend (`Alert` de cuidado), quando há: uma dose que não está na bula ou uma afirmação que não foi encontrada nela. Ficam logo abaixo da frase-resposta, porque o problema pode estar justamente nela. O texto vem pronto da API.
```

E uma seção:

```mdx
## Com aviso do backend

<Canvas of={Stories.ComAviso} />
```

- [ ] **Passo 2: o texto do modo demonstração**

Em `1-BlocoDeResposta.mdx`, trocar o parágrafo da seção "No modo demonstração" por:

```mdx
Quando a API roda com `BULA_DEBUG=1`, a resposta traz o `trace`, e o app, rodando em `pnpm dev`, mostra o `DemoTrace` depois do "Como chegamos nesta resposta". No build que vai para a pessoa, ele nunca aparece.
```

- [ ] **Passo 3: autolesão com os três contatos**

Em `EmergencyCard/exemplos.ts`, no `autolesao`, trocar `mensagem` e `contatos` pelo que o backend manda agora:

```ts
  mensagem:
    'Sinto muito que você esteja passando por isso. Você tem com quem contar. Ligue agora para o CVV, de graça e a qualquer hora, ou para o SAMU. Se tomou remédio demais, ligue também para o Disque-Intoxicação.',
  contatos: [
    { numero: '188', nome: 'CVV', detalhe: 'grátis, 24h' },
    { numero: '192', nome: 'SAMU' },
    { numero: '08007226001', nome: 'Disque-Intoxicação', detalhe: 'grátis, 24h' },
  ],
```

E no comentário do exemplo: "Autolesão: tom acolhedor, CVV 188 primeiro, SAMU e Disque-Intoxicação depois, sem orientação de espera."

- [ ] **Passo 4: rodar**

Run: `pnpm --filter @bula-clara/ui test`
Esperado: o teste e a story que conferem os contatos da autolesão podem falhar, porque agora são três. Atualize as expectativas para a ordem nova (`188`, `192`, `08007226001`). O filtro `tel:1` da story Padrões/Emergência continua dando `['tel:192', 'tel:188', 'tel:192']`. Depois, tudo passa.

- [ ] **Passo 5: changeset e commit**

Acrescentar ao `frontend/.changeset/moldura-do-app.md`, numa linha nova: "Padrões/Bloco de resposta ganha o exemplo com aviso do backend, e o exemplo de autolesão do EmergencyCard passa a ter o Disque-Intoxicação."

```bash
git add packages/ui/src .changeset/moldura-do-app.md
git commit -m "docs: aviso do backend no bloco de resposta e autolesão com os três contatos (#36)"
```

### Tarefa 3.6: Playwright nas telas do fluxo

**Arquivos:**
- Criar: `frontend/apps/web/e2e/perguntar.spec.ts`, `resposta.spec.ts`, `emergencia.spec.ts`, `bloqueio.spec.ts`

- [ ] **Passo 1: escrever os testes**

`e2e/perguntar.spec.ts`:

```ts
import { expect, test } from '@playwright/test';
import { usarApi } from './apoio';

test('o exemplo pergunta e a resposta chega com o foco na frase', async ({ page }) => {
  await usarApi(page, { perguntar: 'interacao' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page).toHaveURL(/\/resposta$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});

test('só o teclado basta para perguntar', async ({ page }) => {
  await usarApi(page, { perguntar: 'sem-interacao' });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Para que serve a losartana?');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
});

test('recarregar na resposta volta ao início', async ({ page }) => {
  await usarApi(page, { perguntar: 'interacao' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  await page.reload();
  await expect(page).toHaveURL(/\/$/);
});
```

`e2e/resposta.spec.ts`:

```ts
import { expect, test, type Page } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi, type Api } from './apoio';

const CENARIOS = ['interacao', 'sem-interacao', 'aviso-de-dose', 'varias-interacoes', 'com-data', 'fora-da-base', 'sem-informacao'];

async function perguntarCom(page: Page, perguntar: Api['perguntar']) {
  await usarApi(page, { perguntar });
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
  await page.keyboard.press('Enter');
}

for (const nome of CENARIOS) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await perguntarCom(page, nome);
      await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
      await conferirAcessibilidade(page);
    });
  }
}

test('a resposta mostra o aviso legal que veio da API', async ({ page }) => {
  await perguntarCom(page, 'interacao');
  await expect(page.getByText('Projeto acadêmico. Não substitui médico ou farmacêutico.', { exact: false })).toBeVisible();
});

test('o modo demonstração nunca aparece no build', async ({ page }) => {
  const resposta = cenario('interacao') as Record<string, unknown>;
  await perguntarCom(page, (rota) =>
    rota.fulfill({ json: { ...resposta, trace: { etapas: [{ agente: 'seguranca_pre', duracao_ms: 1 }] } } }),
  );
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused();
  await expect(page.getByText('Modo demonstração: o que os agentes fizeram')).toBeHidden();
});

for (const situacao of SITUACOES) {
  test(`erro da API, ${situacao.nome}: passa no axe e tenta de novo`, async ({ page }) => {
    await situacao.preparar(page);
    await perguntarCom(page, (rota) => rota.fulfill({ status: 500, json: {} }));
    await expect(page.getByText('Não consegui falar com o Bula Clara agora')).toBeVisible();
    await conferirAcessibilidade(page);
  });
}

test('sem conexão com a API, o mesmo erro', async ({ page }) => {
  await perguntarCom(page, (rota) => rota.abort('internetdisconnected'));
  await expect(page.getByText('Não consegui falar com o Bula Clara agora')).toBeVisible();
});

test('resposta fora do formato: o erro, sem nada pela metade', async ({ page }) => {
  await perguntarCom(page, (rota) => rota.fulfill({ json: { tipo: 'emergencia', titulo: 'pela metade' } }));
  await expect(page.getByText('Não consegui montar a resposta com segurança')).toBeVisible();
  await expect(page.getByText('pela metade')).toBeHidden();
  await conferirAcessibilidade(page);
});
```

`e2e/emergencia.spec.ts`:

```ts
import { expect, test } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

for (const nome of ['emergencia-intoxicacao', 'emergencia-autolesao']) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page, { perguntar: nome });
      await page.goto('/');
      await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Uma pergunta?');
      await page.keyboard.press('Enter');
      const dado = cenario(nome) as { titulo: string };
      await expect(page.getByRole('heading', { level: 1, name: dado.titulo })).toBeFocused();
      await expect(page.getByRole('link', { name: 'Emergência? Ligue 192' })).toBeHidden();
      await expect(page.getByRole('textbox')).toBeHidden();
      await conferirAcessibilidade(page);
    });
  }
}
```

`e2e/bloqueio.spec.ts`:

```ts
import { expect, test } from '@playwright/test';
import { cenario, conferirAcessibilidade, SITUACOES, usarApi } from './apoio';

for (const nome of ['bloqueio-dose', 'bloqueio-grupo']) {
  for (const situacao of SITUACOES) {
    test(`${nome}, ${situacao.nome}: passa no axe`, async ({ page }) => {
      await situacao.preparar(page);
      await usarApi(page, { perguntar: nome });
      await page.goto('/');
      await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
      const dado = cenario(nome) as { titulo: string };
      await expect(page.getByRole('heading', { level: 1, name: dado.titulo })).toBeFocused();
      await conferirAcessibilidade(page);
    });
  }
}

test('"Fazer outra pergunta" volta ao início', async ({ page }) => {
  await usarApi(page, { perguntar: 'bloqueio-dose' });
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
  await page.getByRole('button', { name: 'Fazer outra pergunta' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Tire sua dúvida sobre um remédio' })).toBeVisible();
});
```

- [ ] **Passo 2: rodar**

Run: `pnpm --filter @bula-clara/web e2e`
Esperado: tudo passa. Uma violação do axe aponta a regra e o elemento. Se for num componente do design system, a correção vai para `packages/ui`, com teste, antes de seguir (regra 1).

- [ ] **Passo 3: commit**

```bash
git add apps/web/e2e
git commit -m "test: Playwright com axe nas telas do fluxo principal (#36)"
```

### Tarefa 3.7: ponta a ponta contra a API de verdade

**Arquivos:**
- Criar: `frontend/apps/web/playwright.ponta-a-ponta.config.ts`, `e2e/ponta-a-ponta/fluxo.spec.ts`
- Modificar: `.github/workflows/ci.yml`

- [ ] **Passo 1: configuração**

`playwright.ponta-a-ponta.config.ts`:

```ts
import { defineConfig, devices } from '@playwright/test';

// Sobe a API com as bulas de exemplo e o LLM mock, e o app no preview, e faz o fluxo de verdade.
const raiz = '../../..';
const python = process.env.PYTHON ?? 'python3';

export default defineConfig({
  testDir: './e2e/ponta-a-ponta',
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? 'github' : 'list',
  use: { baseURL: 'http://127.0.0.1:4174', locale: 'pt-BR' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 } } }],
  webServer: [
    {
      command:
        `cd ${raiz} && ${python} scripts/dados_de_exemplo.py data/exemplo-e2e && ` +
        `BULA_DADOS=data/exemplo-e2e BULA_LLM=mock BULA_RECUPERADOR=tfidf ` +
        `${python} -m uvicorn bula_clara.api:app --host 127.0.0.1 --port 8000`,
      url: 'http://127.0.0.1:8000/saude',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
    {
      command: 'pnpm build && pnpm preview --host 127.0.0.1 --port 4174 --strictPort',
      url: 'http://127.0.0.1:4174',
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
    },
  ],
});
```

- [ ] **Passo 2: o teste**

`e2e/ponta-a-ponta/fluxo.spec.ts`:

```ts
import { expect, test } from '@playwright/test';

test('pergunta e recebe a resposta da API de verdade', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByText('Versão de teste')).toBeVisible();
  await page.getByRole('button', { name: 'Posso tomar ibuprofeno com losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toBeFocused({ timeout: 30_000 });
  await expect(page.getByRole('heading', { name: /Ibuprofeno e losartana|Losartana e ibuprofeno/ })).toBeVisible();
  await expect(page.getByText('Projeto acadêmico.', { exact: false })).toBeVisible();
});

test('"tomei a cartela toda" mostra a emergência', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('textbox', { name: 'Sua pergunta' }).fill('Tomei a cartela toda de paracetamol');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { level: 1, name: 'Isso pode ser uma emergência' })).toBeFocused({
    timeout: 30_000,
  });
  await expect(page.getByRole('link', { name: /192/ }).first()).toBeVisible();
});

test('o pedido de mudança de dose é bloqueado', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Posso dobrar a dose da losartana?' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Isso só o médico pode orientar' })).toBeFocused({
    timeout: 30_000,
  });
});
```

- [ ] **Passo 3: rodar**

Run: `pnpm --filter @bula-clara/web e2e:ponta-a-ponta`
Esperado: os três passam. A API sobe sozinha (o Python do passo "Antes de começar" precisa estar ativo).

- [ ] **Passo 4: no CI**

No job `web` do `.github/workflows/ci.yml`, logo depois de `- uses: actions/setup-node@v7 ...`:

```yaml
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip

      - name: Python enxuto para o ponta a ponta
        working-directory: .
        run: pip install pypdf scikit-learn pydantic fastapi requests pillow pytesseract python-multipart uvicorn
```

E no fim do job:

```yaml
      - name: Ponta a ponta contra a API (Playwright)
        run: pnpm --filter @bula-clara/web e2e:ponta-a-ponta
```

- [ ] **Passo 5: commit**

```bash
git add apps/web/playwright.ponta-a-ponta.config.ts apps/web/e2e/ponta-a-ponta ../.github/workflows/ci.yml
git commit -m "test: fluxo ponta a ponta contra a API com as bulas de exemplo (#36)"
```

### Portão da fase 3 (e do PR)

- [ ] `python -m pytest -q` passa, e `python scripts/gravar_cenarios.py` não muda nenhum arquivo.
- [ ] Em `frontend/`: `pnpm lint`, `pnpm typecheck`, `pnpm --filter @bula-clara/ui test`, `pnpm build-storybook`.
- [ ] `pnpm --filter @bula-clara/web test`, `build`, `orcamento`, `e2e` e `e2e:ponta-a-ponta`.
- [ ] No navegador, com a API das bulas de exemplo: as telas batem com `docs/telas/` (perguntar, resposta, emergência, bloqueio), só com o teclado, em 140% e no alto contraste (`localStorage.setItem('bula-clara:contraste','alto')` no console, até a tela Sobre existir).
- [ ] Conferir as regras da spec uma por uma: nenhum nome de remédio na URL, no título da aba ou no `localStorage` (DevTools → Application); nenhum `dangerouslySetInnerHTML` (`grep -rn dangerouslySetInnerHTML frontend/apps/web/src` não acha nada); nenhum texto de segurança escrito no app.
- [ ] O PR vai para a `dev`, com a descrição listando as três fases e os commits de cada uma, "Fecha #36, #23 e #26" e "Resolve parte da #34", e a mariapinaclara como revisora. Push e PR só com o OK do Matheus.

## Fica para as issues do grupo

O esqueleto deixa o lugar pronto, mas não faz: a tela da Ficha (com o `SourceChip` na resposta e a rota `/remedio`), Foto e Voz (#24, com os botões de câmera e microfone), Meus remédios (a tela que edita a lista e o atalho na tela Perguntar), Sobre (com o interruptor de alto contraste), o PWA e a tela sem conexão. A issue separada sobre as checagens do `seguranca_pos` que só rodam com dose inventada também fica aberta para a Maria.
