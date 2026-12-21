# Skill `refactor-arch` — Auditoria e Refatoração Arquitetural Automatizada

Entrega do desafio **"Criação de Skills — Refatoração Arquitetural Automatizada"** do MBA em Engenharia de Software com IA (Full Cycle), módulo *Desenvolvimento de Software e Aplicações com IA*.

Este repositório é um fork de [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill) e contém:

| Entregável | Onde |
|---|---|
| Skill completa (SKILL.md + 5 arquivos de referência) | `*/.claude/skills/refactor-arch/` (cópias idênticas nos 3 projetos) |
| Código refatorado dos 3 projetos (resultado da Fase 3) | `code-smells-project/`, `ecommerce-api-legacy/`, `task-manager-api/` |
| Relatórios de auditoria (saída da Fase 2) | `reports/audit-project-1.md`, `reports/audit-project-2.md`, `reports/audit-project-3.md` |
| Documentação | este `README.md` |

Ferramenta utilizada: **Claude Code** (custom skills em `.claude/skills/`).

---

## A) Análise Manual

Antes de escrever a skill, li o código dos três projetos linha a linha. A tabela de cada projeto lista os problemas com a severidade (escala do enunciado: CRITICAL / HIGH / MEDIUM / LOW), o local exato e por que ele importa. Esses achados viraram os "sinais de detecção" do catálogo de anti-patterns.

### Projeto 1 — `code-smells-project` (Python/Flask, API de E-commerce)

4 arquivos na raiz (`app.py`, `controllers.py`, `models.py`, `database.py`, ~780 linhas), SQLite via `sqlite3` cru.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **SQL Injection** em praticamente todas as queries (concatenação de strings com dados do request) | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140-166, 174, 188-192, 220-224, 279-281, 289-297` | O login (`models.py:109-111`) é burlável com `' OR '1'='1`; a busca permite ler qualquer tabela via `UNION` (o `sqlite3` recusa múltiplos comandos, então não dá para apagar por ela) |
| 2 | CRITICAL | **Endpoints administrativos sem autenticação**: `/admin/reset-db` apaga todas as tabelas e `/admin/query` executa SQL arbitrário vindo do body | `app.py:47-57`, `app.py:59-78` | Qualquer cliente anônimo destrói ou exfiltra o banco inteiro |
| 3 | CRITICAL | **Credenciais hardcoded e expostas**: `SECRET_KEY` literal e devolvida pelo `/health` junto com `db_path` e `debug` | `app.py:7`, `controllers.py:285-289` | O segredo de assinatura vaza no código e numa resposta pública |
| 4 | CRITICAL | **Senhas em texto puro**, comparadas no SQL e devolvidas em `GET /usuarios` e `GET /usuarios/<id>` | `database.py:75-79`, `models.py:83, 99, 109-111, 126-129` | Vazamento de todas as senhas por um GET sem autenticação |
| 5 | CRITICAL | **God File**: `models.py` concentra SQL, regra de negócio e formatação de 4 domínios (produtos, usuários, pedidos, relatórios) | `models.py:1-314` | Impossível testar ou alterar um domínio isoladamente |
| 6 | HIGH | **Debug ligado e bind em 0.0.0.0** em código que se declara "producao" | `app.py:8, 88`, `controllers.py:286-288` | O debugger do Werkzeug exposto na rede permite execução remota de código |
| 7 | HIGH | **Conexão global mutável** compartilhada entre threads (`global db_connection`, `check_same_thread=False`) | `database.py:4-11` | Condições de corrida e estado difícil de isolar em testes |
| 8 | HIGH | **Criação de pedido sem transação**: a checagem de estoque e a baixa acontecem em passos separados | `models.py:133-169` | Race condition (estoque negativo) e pedido parcialmente gravado se algo falhar |
| 9 | HIGH | **Regra de negócio e efeitos colaterais no lugar errado**: notificações simuladas com `print` no controller; descontos por faixa de faturamento no "model" | `controllers.py:208-210, 247-250`, `models.py:256-262` | Viola MVC/SRP; não dá para trocar o canal de notificação nem testar a regra |
| 10 | MEDIUM | **Queries N+1** com `cursor2`/`cursor3` aninhados | `models.py:171-201`, `models.py:203-233` | 1 + N + N×M queries para listar pedidos |
| 11 | MEDIUM | **Error handling repetido e vazando detalhes** (`except Exception as e: return str(e)` em todo handler) | `controllers.py:10-12, 21-22, 60-62, ...` | Mensagens internas vazam para o cliente; não há handler central |
| 12 | MEDIUM | **Validação ausente ou duplicada**: `login` e `atualizar_status` quebram com body vazio (500); o update de produto não valida categoria nem tamanho do nome como o create valida | `controllers.py:169-170, 239-240, 24-62 vs 64-96` | Entrada inválida vira 500 e as regras divergem entre create e update |
| 13 | MEDIUM | **Duplicação**: mapeamento row→dict copiado; `get_pedidos_usuario` e `get_todos_pedidos` quase idênticos | `models.py:12-21, 31-40, 304-313`, `models.py:171-233` | Toda mudança de schema precisa ser replicada em N lugares |
| 14 | LOW | **Magic numbers/strings**: faixas 10000/5000/1000 e taxas 0.1/0.05/0.02; listas de categorias e status inline | `models.py:257-262`, `controllers.py:52, 242` | A regra de negócio fica escondida em literais |
| 15 | LOW | **`print` como log** | `controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 208-210, 219, 248, 250`, `app.py:56, 83-86` | Sem nível, sem destino configurável; loga e-mails de usuários |
| 16 | LOW | **Imports não usados** e nomes que sombreiam builtins (`id`) | `models.py:2`, `database.py:2`, `controllers.py:56, 160` | Ruído e risco de bugs sutis |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

3 arquivos em `src/` (~180 linhas), SQLite **em memória** via `sqlite3` com callbacks.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **Credenciais hardcoded**: senha de banco, chave do gateway (`pk_live_...`) e usuário SMTP num objeto `config` | `src/utils.js:1-7` | Segredos de produção versionados no repositório |
| 2 | CRITICAL | **Dados de cartão e chave do gateway em log** | `src/AppManager.js:45` | Viola PCI-DSS; o número completo do cartão vai para o stdout |
| 3 | CRITICAL | **God Class `AppManager`**: cria o banco, faz o seed, registra rotas e contém checkout, relatório e exclusão | `src/AppManager.js:4-139` | Nenhuma separação de camadas; nada é testável isoladamente |
| 4 | CRITICAL | **"Hash" de senha caseiro** (`badCrypto`: base64 repetido, truncado em 10 chars, sem salt); senha padrão `123456` quando omitida; seed em texto puro | `src/utils.js:17-23`, `src/AppManager.js:18, 68` | Reversível e com colisões triviais; contas criadas com senha conhecida |
| 5 | CRITICAL | **Relatório financeiro administrativo e exclusão de usuário sem autenticação** | `src/AppManager.js:80, 131` | Qualquer pessoa lê o faturamento e apaga usuários |
| 6 | HIGH | **Integridade quebrada**: o DELETE de usuário deixa matrículas e pagamentos órfãos (a própria resposta admite); o checkout grava matrícula + pagamento + auditoria sem transação | `src/AppManager.js:131-137`, `src/AppManager.js:50-63` | Dados inconsistentes e relatórios financeiros errados |
| 7 | HIGH | **Regra de negócio dentro da rota**: a aprovação do pagamento é decidida por `cc.startsWith("4")` no handler HTTP | `src/AppManager.js:28-78` (regra na linha 46) | Gateway acoplado à camada HTTP; impossível trocar ou testar |
| 8 | HIGH | **Estado global mutável** exportado (`globalCache`, `totalRevenue`) | `src/utils.js:9-15, 25` | Estado compartilhado implícito entre módulos e requisições |
| 9 | MEDIUM | **Callback hell**: 5 níveis no checkout; contadores manuais de pendência no relatório | `src/AppManager.js:37-77, 83-128` | Ilegível, com erros engolidos e risco de resposta dupla |
| 10 | MEDIUM | **Queries N+1** no relatório financeiro (por curso → matrículas → usuário + pagamento) | `src/AppManager.js:89-127` | 1 + C + 2·E queries por chamada |
| 11 | MEDIUM | **Erros ignorados**: `err` descartado em vários callbacks (`enrollments` pode ser `undefined` → crash do processo) | `src/AppManager.js:57, 92-93, 104, 106, 133` | Uma falha de banco derruba o servidor |
| 12 | MEDIUM | **Validação mínima**: sem formato de e-mail nem tipo de `c_id`/cartão; `pwd` opcional | `src/AppManager.js:35` | Dados inválidos chegam ao banco |
| 13 | LOW | **Nomes crípticos** (`u`, `e`, `p`, `cid`, `cc`, `self`) e nomes enganosos (`AppManager`, `badCrypto`, `utils` guardando config) | `src/AppManager.js:26, 29-33`, `src/utils.js:17` | Dificulta leitura e manutenção |
| 14 | LOW | **`console.log` como log, magic strings `'PAID'`/`'DENIED'` e import não usado (`totalRevenue`)** | `src/AppManager.js:2, 45-46, 108`, `src/utils.js:13` | Ruído e estado sem uso |

### Projeto 3 — `task-manager-api` (Python/Flask, Task Manager)

Já tem `models/`, `routes/`, `services/` e `utils/` (Flask-SQLAlchemy), mas as camadas vazam.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **Credenciais hardcoded**: `SECRET_KEY` e senha de SMTP em texto | `app.py:13`, `services/notification_service.py:7-10` | Segredos versionados |
| 2 | CRITICAL | **Hash de senha com MD5** sem salt; senha mínima de 4 caracteres | `models/user.py:27-32`, `routes/user_routes.py:64`, `utils/helpers.py:114` | MD5 é quebrado por rainbow tables em segundos |
| 3 | HIGH | **Hash da senha exposto nas respostas** (`to_dict` inclui `password`), inclusive no login e no cadastro | `models/user.py:16-25` → `routes/user_routes.py:33, 85, 129, 209` | Vaza o hash de qualquer usuário via `GET /users/<id>` |
| 4 | HIGH | **Autenticação falsa**: token `fake-jwt-token-<id>`, previsível; nenhum endpoint verifica auth | `routes/user_routes.py:210` | Qualquer um forja o token de qualquer usuário |
| 5 | HIGH | **Rotas "gordas"**: validação, queries ORM, cálculos e serialização dentro dos handlers; o helper `process_task_data` existe mas não é usado | `routes/task_routes.py:11-63, 85-154, 156-223`, `routes/report_routes.py:12-101`, `utils/helpers.py:57-108` | A "separação de camadas" é só de pastas: não há controllers |
| 6 | HIGH | **Debug ligado e bind em 0.0.0.0** | `app.py:34` | Werkzeug debugger exposto |
| 7 | MEDIUM | **Queries N+1**: `User.query.get`/`Category.query.get` por task; `len(u.tasks)` por usuário; `count()` por categoria | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:53-68, 159-164` | Cresce linearmente com o volume de dados |
| 8 | MEDIUM | **Duplicação da regra "overdue"** em 6 lugares, apesar de existir `Task.is_overdue()`; `to_dict` reimplementado à mão | `routes/task_routes.py:17-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135`, `models/task.py:50-60` | A regra pode divergir entre endpoints |
| 9 | MEDIUM | **APIs deprecated**: `datetime.utcnow()` (deprecated no Python 3.12+, gera `DeprecationWarning` no seed) e `Model.query.get()` (legacy no SQLAlchemy 2.x) | `models/*.py` (defaults), `routes/task_routes.py:31, 42, 51, 67, 117, ...`, `seed.py:66-74` | Vão ser removidas; substitutos: `datetime.now(timezone.utc)` e `db.session.get()` |
| 10 | MEDIUM | **Error handling inconsistente**: `except:` bare; `update_category` quebra com body vazio; `priority` string → `TypeError` → 500 | `routes/task_routes.py:62, 113, 137, 204, 236`, `routes/report_routes.py:196-197` | Erros de cliente viram 500 e exceções são engolidas |
| 11 | MEDIUM | **`NotificationService` acoplado** a `smtplib` e guardando notificações numa lista em memória | `services/notification_service.py:4-25` | Sem injeção de dependência; estado perdido a cada restart |
| 12 | LOW | **Imports não usados** (`os`, `sys`, `json`, `time`, `hashlib`) | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:8`, `utils/helpers.py:3-7`, `models/task.py:3` | Ruído |
| 13 | LOW | **Magic numbers/strings** (prioridade 1..5, listas de status e roles repetidas, 200/3/4) apesar das constantes existentes em `helpers.py` | `routes/task_routes.py:96-114, 177-183`, `utils/helpers.py:110-116` | Constantes definidas e ignoradas |
| 14 | LOW | **`print` como log** e `type(x) == list` | `routes/task_routes.py:141, 149, 153, 210, 219, 234`, `routes/user_routes.py:83, 89, 147` | Fora do idioma da linguagem |

---

## B) Construção da Skill

### Estrutura

```
.claude/skills/refactor-arch/
├── SKILL.md                              # o "prompt": papel, regras invioláveis, 3 fases, formato de saída
├── references/
│   ├── project-analysis.md               # Análise de projeto (Fase 1)
│   ├── anti-patterns-catalog.md          # Catálogo de anti-patterns (Fase 2)
│   ├── report-template.md                # Template de relatório (Fase 2)
│   ├── mvc-guidelines.md                 # Guidelines de arquitetura MVC (Fase 3)
│   └── refactoring-playbook.md           # Playbook de refatoração (Fase 3)
└── scripts/
    ├── scan_signals.sh                   # varredura determinística dos sinais objetivos (Fase 2; --strict na Fase 3)
    └── check_report.sh                   # valida o relatório da Fase 2 contra o template
```

| Área obrigatória | Arquivo | Destaques |
|---|---|---|
| Análise de projeto | `project-analysis.md` | Tabelas de evidência → linguagem/framework/banco; inferência de domínio pelos nomes de tabelas/rotas; padrões de grep para inventariar endpoints por framework; classificação da arquitetura (monolítica, God Class, parcialmente em camadas, em camadas) |
| Catálogo de anti-patterns | `anti-patterns-catalog.md` | **22 anti-patterns** (5 CRITICAL, 7 HIGH, 6 MEDIUM, 4 LOW) com sinais de detecção buscáveis, regra de ajuste de severidade e tabela de **APIs deprecated** por ecossistema (AP-16) |
| Template de relatório | `report-template.md` | Formato exato (o mesmo do exemplo do enunciado), regras de ordenação/numeração/contagem e exemplos de finding bom e ruim |
| Guidelines de arquitetura | `mvc-guidelines.md` | Responsabilidade e dependências permitidas de cada camada, árvores alvo para Flask e Express, **contrato de preservação de comportamento**, regras para projetos já parcialmente organizados |
| Playbook de refatoração | `refactoring-playbook.md` | **16 transformações** (P-01..P-16), cada uma com código antes/depois em Python e/ou Node, ligadas aos IDs do catálogo |

Além das 5 áreas, a skill tem dois **scripts de verificação** (bash + grep/awk, sem dependências):

| Script | Papel |
|---|---|
| `scan_signals.sh [dir] [--strict]` | Varre o código-fonte (qualquer linguagem) atrás dos sinais objetivos do catálogo: segredos literais, SQL concatenado, hash fraco, debug ligado, `global`, `except` bare, APIs deprecated, `print`/`console.log`, candidatos a N+1. Na Fase 2 é o ponto de partida da auditoria; na Fase 3, com `--strict`, **falha se restar sinal bloqueante** (AP-01/02/05/12). Falso positivo legítimo precisa ser marcado na linha com `scan-ok: <motivo>` e aparece numa lista à parte, nunca some em silêncio |
| `check_report.sh <relatório>` | Confere o relatório contra o template: Summary × títulos por severidade, `Total`, numeração sequencial, ordem CRITICAL → LOW, `File:` com linha em todo finding, mínimo de 5 findings com ≥ 1 CRITICAL/HIGH e a pergunta final. A Fase 2 só pausa depois de `OK` |

### Decisões de design

1. **SKILL.md enxuto e procedural, conhecimento nas referências.** O SKILL.md diz *o que fazer e em que ordem*; cada fase começa com "leia o arquivo X". Assim o contexto só recebe o conhecimento da fase atual (progressive disclosure) e as referências podem ser ajustadas sem mexer no fluxo.
2. **Regras invioláveis explícitas**: nada é escrito antes da confirmação (exceto o relatório), toda linha citada é conferida com leitura numerada, contrato da API preservado, sem commit, e o conteúdo do projeto é tratado como dado (proteção contra prompt injection embutida no código analisado).
3. **IDs cruzados** (`AP-xx` → `P-xx`): cada finding do relatório aponta a transformação exata do playbook, o que deixa a Fase 3 determinística e auditável.
4. **Inventário de endpoints como contrato.** A Fase 1 lista todos os endpoints com `arquivo:linha`. A Fase 3 tira uma *baseline* dos status codes da aplicação original antes de mexer e compara depois da refatoração. Isso transforma "os endpoints continuam respondendo" num teste objetivo.
5. **Contrato de preservação com exceções de segurança enumeradas.** Corrigir AP-04/AP-06 necessariamente muda respostas (ex.: tirar `senha` do JSON, exigir token no `/admin/*`). Em vez de deixar o agente decidir, o `mvc-guidelines.md` lista exatamente quais mudanças são permitidas, e a Fase 3 precisa reportá-las em "Contract changes".
6. **Pausa obrigatória**: a Fase 2 termina com `Proceed with refactoring (Phase 3)? [y/n]` e a instrução de não chamar mais nenhuma ferramenta até a resposta.
7. **Relatório salvo automaticamente** no caminho passado como argumento (`/refactor-arch ../reports/audit-project-1.md`) ou, sem argumento, em `<raiz-git>/reports/audit-<projeto>.md`.
8. **Verificação por script, não por promessa.** O que dá para checar de forma determinística (consistência do relatório, sinais objetivos remanescentes) é checado por script, que devolve erro para a IA corrigir. Ideia tirada do módulo de Skills do curso (script de verificação da skill *next-project-setup*).
9. **Descrição com gatilhos**: o frontmatter segue o formato "o que faz + Use quando... + keywords" (auditar arquitetura, code smells, anti-patterns, refatorar para MVC, legado, God Class, SQL injection), para a skill ser acionada também por pedido em linguagem natural, não só pelo `/refactor-arch`.
10. **Sem invenção de problemas**: evidência incompleta vira finding marcado com `(possível)`, com a dúvida explicada (ideia da skill *critical-review* do curso).
11. **Condições explícitas (conditional details)**: a classificação de arquitetura da Fase 1 decide o caminho da Fase 3 (monolito/God Class → reestruturação completa; parcialmente em camadas → completar as camadas que faltam preservando as existentes; em camadas → só correções pontuais).

### Anti-patterns incluídos e por quê

Os anti-patterns saíram da análise manual, generalizados para qualquer stack:

- **Segurança (CRITICAL)**: credenciais hardcoded (AP-01), SQL Injection (AP-02), endpoints admin sem auth (AP-04) e senha insegura (AP-05) aparecem em pelo menos 2 dos 3 projetos e são os de maior impacto.
- **Arquitetura MVC/SOLID (CRITICAL/HIGH)**: God Class/File (AP-03, projetos 1 e 2), Fat Controller (AP-07), estado global (AP-08), acoplamento sem DI (AP-09), integridade/transação (AP-10), auth falsa (AP-11), config insegura (AP-12).
- **Qualidade/performance (MEDIUM)**: N+1 (AP-13, nos 3 projetos), validação (AP-14), error handling (AP-15), **APIs deprecated (AP-16, exigência do desafio)**, callback hell (AP-17, específico de Node) e duplicação (AP-18).
- **Legibilidade (LOW)**: magic numbers (AP-19), nomes (AP-20), print/console.log (AP-21), código morto (AP-22).

### Como garanti que a skill é agnóstica de tecnologia

- **Nenhuma instrução assume stack**: a Fase 1 detecta a stack a partir de evidências (manifestos, imports) e as referências têm variantes por ecossistema (Python, Node e uma linha guia para Go/Java/Ruby/PHP/C#).
- **Sinais de detecção em ambas as linguagens** (ex.: SQL concatenado em Python *e* template literals em JS; `hashlib.md5` *e* `createHash('md5')`).
- **Árvores MVC alvo para Flask e Express** e uma regra geral de mapeamento de camadas para outras stacks.
- **Adaptação ao nível de organização**: a seção "Regras para projetos já parcialmente organizados" manda preservar o que já está correto (ex.: manter `routes/` em vez de renomear para `views/`) e mover só o que viola as regras de camada.
- **Validação genérica**: venv/npm isolados, checagem de porta livre, boot em background com poll de readiness, `curl` em todos os endpoints do inventário.
- **Teste real**: a skill foi copiada sem nenhuma alteração para os 3 projetos e executada em **sessões novas do Claude Code, sem o contexto da conversa em que foi escrita** (ver Resultados).

### Desafios encontrados e como resolvi

| Desafio | Solução |
|---|---|
| No macOS, **a porta 5000 é ocupada pelo AirPlay Receiver**: as chamadas da baseline voltavam 403 sem nunca chegar no Flask | A skill checa a porta com `lsof` antes de subir, usa uma porta livre via `PORT` e exige que o app refatorado leia a porta da config |
| **Corrigir segurança muda o contrato** (campos removidos, 401 em rotas admin), o que conflita com "os endpoints originais continuam respondendo" | Contrato de preservação com lista fechada de mudanças permitidas + seção "Contract changes" no resumo final + chamadas autenticadas na validação |
| **Seeds com senha em texto puro**: depois de trocar para hash forte, o login de exemplo deixaria de funcionar | O playbook (P-05) manda gravar o hash da mesma senha no seed, e a validação testa o login com as credenciais de exemplo |
| **Projeto 3 já "organizado"** poderia levar o agente a dizer que não há o que fazer, ou a reescrever tudo | Classificação de arquitetura na Fase 1 + regras específicas para projetos parcialmente organizados |
| Linhas imprecisas nos findings | Regra inviolável: conferir toda linha com leitura numerada; o template rejeita finding sem `arquivo:linha` |
| **1ª execução**: o Summary do relatório do projeto 3 veio com a contagem trocada (HIGH 5 / LOW 4 em vez de 4 / 5), pego só na revisão humana | Criado o `check_report.sh`, que reproduz e detecta exatamente esse erro; a Fase 2 só pausa depois de o script aprovar |
| A re-checagem "zero anti-patterns" da Fase 3 dependia do julgamento do agente | `scan_signals.sh --strict` como portão objetivo, com marcador `scan-ok: <motivo>` para falsos positivos legítimos (ex.: SQL montado só com placeholders) |
| **2ª execução**: o scanner não pegou `dbPass: "..."` no projeto 2 (o agente incluiu o achado manualmente). Causa: o trecho `["'\]]` do regex é lido de forma diferente pelo grep BSD do macOS (via `xargs`) e pelo GNU grep | Trocado pela forma portátil `[]"']` e testado com o `/usr/bin/grep`; o scanner passou a pegar também o `email_password` do projeto 3 |

---

## C) Resultados

### Como a execução foi feita

Para provar que a skill funciona **sem depender do contexto em que foi escrita**, cada projeto foi processado numa **sessão nova do Claude Code** (sem histórico), aberta na pasta do projeto, com o comando `/refactor-arch ../reports/audit-project-N.md`. Em cada sessão:

1. a skill imprimiu a Fase 1, rodou o `scan_signals.sh`, gerou o relatório da Fase 2 e o validou com o `check_report.sh`;
2. **parou** em `Proceed with refactoring (Phase 3)? [y/n]` sem tocar em nenhum arquivo do projeto (conferido com `git status`);
3. depois do `y` humano, tirou uma baseline do app original, refatorou, subiu o app, chamou os endpoints, comparou com a baseline e rodou `scan_signals.sh --strict`.

Houve **duas execuções completas**. A 1ª (commit `c5356d2`) revelou o erro de contagem que motivou os scripts. A skill foi melhorada (v2), o código dos 3 projetos voltou ao estado legado (commit `146e202`) e tudo foi executado de novo. Depois, validei os 3 apps **de forma independente** (fora das sessões), com banco novo e porta livre (logs abaixo).

**O repositório contém a saída da 2ª execução mais as correções de um code review.** A saída pura da skill está no commit `878fcd0`. Em seguida, outra sessão isolada revisou tudo, e as correções foram feitas fora da skill (seção seguinte).

### Correções após o code review

O review não achou problemas críticos, mas achou casos que a validação da Fase 3 não cobria:

| Onde | O que foi corrigido |
|---|---|
| P1 | `.env` passa a ser carregado; IDs acima de 64 bits davam 500; preço `NaN`/`Infinity` era aceito; `/admin/query` não lê mais a coluna `senha` (volta `null`) |
| P2 | Erros 4xx do Express (413, 415, URL malformada) viravam 500; leituras podiam ver dados de uma transação ainda aberta; cache que nunca era lido foi removido |
| P3 | Com SMTP ligado, `POST /tasks` gravava a task e respondia 500 por causa do acento no assunto; token admin com acento dava 500; tipos errados no body davam 500; dependências sem uso foram removidas |
| Relatórios | Um finding HIGH falso saiu do relatório 3 (19 → 18). Cada relatório tem uma seção "Errata" |
| Skill | Exemplos do playbook (405 virava 500; token não ASCII), regra para mudanças de integridade, separação entre "deprecated" e "idioma antigo", e o `scan_signals.sh`, que aprovava em silêncio projetos em caminhos com espaço |

A skill corrigida **não** foi executada de novo nos 3 projetos: os relatórios vieram da versão do commit `878fcd0`.

### Resumo das auditorias

| Projeto | Stack detectada | Arquitetura detectada | Arquivos / LOC | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | Python + Flask 3.1.1 (SQLite cru) | Monolítica / flat | 4 / ~780 | 6 | 6 | 4 | 4 | **20** |
| 2 — ecommerce-api-legacy | Node.js + Express 4.18 (SQLite em memória) | God Class | 3 / ~180 | 5 | 6 | 5 | 4 | **20** |
| 3 — task-manager-api | Python + Flask 3.0.0 (Flask-SQLAlchemy) | Parcialmente em camadas | 15 / ~1158 | 4 | 4 | 6 | 4 | **18** |

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md). Os três passam no `check_report.sh`.

**Cobertura da análise manual:** os principais problemas da seção A foram todos encontrados pela skill (SQL Injection, credenciais, endpoints admin sem auth, senhas inseguras, God Class/File, transações, N+1, error handling, validação, magic numbers, prints, código morto), bem acima do mínimo de 5 por projeto.

**APIs deprecated:** projeto 3: `datetime.utcnow()` (deprecated) e `Model.query.get()` (legada no SQLAlchemy 2.x), no finding #12; projetos 1 e 2: nenhuma. Callbacks do `sqlite3` (projeto 2, #16) e `type(x) == list` (projeto 3) aparecem nos relatórios como idiomas antigos, não como deprecated.

### Antes × depois

**Projeto 1 — code-smells-project** (monolítico → MVC completo em `src/`)

```
ANTES                          DEPOIS
app.py        (rotas+admin)    app.py                      entry point: create_app() + run(HOST/PORT/DEBUG da config)
controllers.py                 .env.example
models.py     (God File)       src/
database.py   (conexão global)   app.py                    composition root
requirements.txt                 container.py              injeta models e services nos controllers
                                 config/settings.py        variáveis de ambiente
                                 database.py               conexão por request (flask.g), schema, seed com hash, migração de senhas legadas
                                 models/                   produto, usuario, pedido, admin (SQL parametrizado)
                                 controllers/              produto, usuario, pedido, relatorio, admin, health
                                 views/                    Blueprints: home, produto, usuario, pedido, relatorio, admin
                                 services/notification_service.py
                                 middlewares/              error_handler.py, auth.py (require_admin)
                                 utils/                    constants, errors, validators
```

**Projeto 2 — ecommerce-api-legacy** (God Class → MVC com async/await)

```
ANTES                          DEPOIS
src/app.js                     src/server.js               entry point (npm start)
src/AppManager.js (God Class)  src/app.js                  composition root (DI)
src/utils.js  (config+estado)  src/config/index.js         variáveis de ambiente
                               src/database/               connection.js (Promise + transaction()), schema.js (seed com hash)
                               src/models/                 user, course, enrollment, payment, auditLog, report (1 JOIN)
                               src/controllers/            checkout, report, user
                               src/routes/                 checkout, admin, user (camada View)
                               src/services/               paymentGateway (simulado, injetável), passwordHasher (scrypt), logger
                               src/middlewares/            auth (requireAdmin), errorHandler, asyncHandler
                               src/utils/                  constants, errors, validators
```

**Projeto 3 — task-manager-api** (parcialmente organizado → camadas completas, preservando as pastas existentes)

```
ANTES                          DEPOIS
app.py  (config hardcoded)     app.py                      entry point + create_app() (composition root)
database.py                    config/settings.py          variáveis de ambiente / .env          ← NOVO
models/  (MD5, to_dict c/ pw)  models/                     hash Werkzeug, to_dict sem senha, is_overdue() como fonte única
routes/  (regra + ORM)         controllers/                base, task, user, category, report    ← NOVO
services/notification_service  routes/                     blueprints só HTTP (task, user, category, report, health)
utils/helpers.py (não usado)   services/                   notification (sem estado, SMTP via config), token_service (token assinado)
seed.py                        middlewares/                error_handler, auth (require_admin)  ← NOVO
                               utils/                      constants, validators, errors, time (helpers.py removido)
```

### Mudanças de contrato intencionais (segurança)

| Projeto | Mudança |
|---|---|
| 1 | `senha` removida de `GET /usuarios*`; `secret_key`/`db_path`/`debug` removidos do `/health`; `/admin/reset-db`, `/admin/query` e `/relatorios/vendas` exigem `X-Admin-Token` (401 sem token, 403 com token errado); `/admin/query` aceita só um `SELECT`; login com SQL injection: 200 → 401; entradas inválidas: 500 → 400. **Entradas antes aceitas:** `PUT /pedidos/<id>/status` de pedido inexistente 200 → 404; `POST /usuarios` com e-mail repetido 201 → 409 ou sem formato válido 201 → 400; `PUT /produtos/<id>` com categoria inválida ou nome curto 200 → 400; pedido com quantidade ≤ 0 ou decimal e produto com estoque decimal ou acima de 64 bits 201 → 400 |
| 2 | `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem `X-Admin-Token` (o `api.http` foi atualizado); o DELETE apaga matrículas e pagamentos em cascata numa transação (mensagem passa a ser "Usuário deletado"); checkout recusado não grava mais o usuário; o cartão não vai mais para o log (só os 4 últimos dígitos); entradas que derrubavam o processo agora voltam 400. **Entradas antes aceitas:** `DELETE /api/users/abc` 200 → 400; checkout de usuário existente com `pwd` numérico 200 → 400 |
| 3 | `password` removido das respostas de usuário e do login; `token` do login agora é assinado (itsdangerous); `/reports/*`, `DELETE /users/<id>` e `DELETE /categories/<id>` exigem admin; `priority` e outros campos com tipo errado: 500 → 400; `POST /tasks` com `user_id` envia e-mail de notificação se `SMTP_HOST` estiver definido (o legado nunca enviava; falha de envio só vai para o log). **Entradas antes aceitas:** `PUT /users/<id>` com `name` vazio 200 → 400; `priority` decimal (ex.: 2.5) 201 → 400 |

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** — Linguagem detectada corretamente | ✅ Python | ✅ JavaScript (Node) | ✅ Python |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express 4.18 | ✅ Flask 3.0.0 |
| Domínio da aplicação descrito corretamente | ✅ E-commerce | ✅ LMS com checkout | ✅ Task Manager |
| Número de arquivos analisados condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2** — Relatório segue o template | ✅ (`check_report.sh` OK) | ✅ (`check_report.sh` OK) | ✅ (`check_report.sh` OK) |
| Cada finding tem arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Findings ordenados por severidade | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 20 | ✅ 20 | ✅ 18 |
| Detecção de APIs deprecated (se aplicável) | ✅ (nenhuma, declarado) | ✅ | ✅ |
| Skill pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3** — Estrutura de diretórios segue MVC | ✅ | ✅ | ✅ |
| Configuração extraída para módulo de config | ✅ | ✅ | ✅ |
| Models criados para abstrair dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ `src/views/` | ✅ `src/routes/` | ✅ `routes/` |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ `app.py` | ✅ `src/server.js` | ✅ `app.py` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem corretamente | ✅ | ✅ | ✅ |
| `scan_signals.sh --strict` sem sinais bloqueantes | ✅ 0 (3 `scan-ok`) | ✅ 0 | ✅ 0 |

### Logs das aplicações rodando após a refatoração

Validação independente, feita fora das sessões que refatoraram, com banco novo e `ADMIN_TOKEN=tok123`. Usei portas diferentes de 5000 por causa do AirPlay no macOS.

**Projeto 1** (`PORT=5071 python app.py`)
```
GET  /                                200    POST /produtos                       201
GET  /health                          200    PUT  /produtos/11                    200
GET  /produtos                        200    POST /usuarios                       201
GET  /produtos/1                      200    POST /login (admin@loja.com)         200
GET  /produtos/busca?q=mouse          200    POST /login (' OR '1'='1)            401  ← SQLi bloqueada
GET  /usuarios                        200    POST /pedidos                        201
GET  /usuarios/1                      200    PUT  /pedidos/1/status               200
GET  /pedidos                         200    GET  /relatorios/vendas (sem token)  401
GET  /pedidos/usuario/2               200    GET  /relatorios/vendas (token)      200
POST /admin/query SELECT (token)      200    POST /admin/query DELETE (token)     400
DELETE /produtos/11                   200    tracebacks no log: 0
GET /usuarios/1 → {"dados":{"criado_em":"...","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"sucesso":true}   (sem senha)
GET /health     → {"ambiente":"producao","counts":{...},"database":"connected","status":"ok","versao":"1.0.0"}         (sem secret_key)
```

**Projeto 2** (`PORT=3071 npm start`)
```
POST /api/checkout (cartão 4...)             {"msg":"Sucesso","enrollment_id":2}       [200]
POST /api/checkout (cartão 5...)             Pagamento recusado                        [400]
POST /api/checkout (campos faltando)         Bad Request                               [400]
GET  /api/admin/financial-report (sem token) Autenticação de administrador requerida   [401]
GET  /api/admin/financial-report (token)     [{"course":"Clean Architecture","revenue":997,...},{"course":"Docker",...}] [200]
DELETE /api/users/1 (token)                  Usuário deletado                          [200]
log: 2026-12-20T09:36:38Z [INFO] LMS API rodando na porta 3071
log: 2026-12-20T09:36:39Z [INFO] Processando pagamento de 497 no cartão final 4444
```

**Projeto 3** (`python -W error::DeprecationWarning seed.py && PORT=5072 python app.py`)
```
seed: 3 usuários / 4 categorias / 10 tasks (sem nenhum DeprecationWarning)
GET  / /health /tasks /tasks/1 /tasks/search?q=login /tasks/stats              200
GET  /users /users/1 /users/1/tasks /categories                                200
GET  /reports/summary  (sem token) 401 | (token) 200
GET  /reports/user/1   (sem token) 401 | (token) 200
POST /tasks 201 | PUT /tasks/11 200 | PUT /tasks/11 priority="x" 400 | DELETE /tasks/11 200
POST /users 201 | PUT /users/4 200 | DELETE /users/4 (token) 200
POST /categories 201 | PUT /categories/5 200 | DELETE /categories/5 (sem token) 401 | (token) 200
POST /login (joao@email.com / 1234) 200 → token assinado "eyJ1c2VyX2lkIjoxfQ..."
GET /users/1 → chaves: active, created_at, email, id, name, role, tasks   (sem password)
tracebacks no log: 0
```

### Observações sobre o comportamento em stacks diferentes

- **Monolito Python (P1)**: reestruturação completa em `src/`, com um `container.py` para a injeção de dependências. A skill também criou uma migração no boot que re-hasheia senhas em texto puro de bancos `loja.db` antigos, para não quebrar instalações existentes.
- **Node/Express (P2)**: a skill aplicou transformações próprias do ecossistema: wrapper Promise sobre o `sqlite3` de callbacks (P-09), `asyncHandler` para o error middleware, `transaction()` serializada e `crypto.scrypt` nativo para não adicionar dependências. Ela **não** acusou SQL Injection, corretamente, porque o código já usava placeholders `?`; o catálogo não gera falso positivo só por existir SQL cru.
- **Projeto parcialmente organizado (P3)**: a classificação "parcialmente em camadas" levou a skill pelo caminho de **completar as camadas**, não de reescrever. Ela manteve `models/`, `routes/` e `services/`, criou só `controllers/`, `middlewares/` e `config/`, fez de `Task.is_overdue()` a fonte única da regra que estava duplicada em 6 lugares e removeu o `helpers.py` morto.
- **Ajuste de severidade justificado**: no P1, a exposição de senhas subiu de HIGH para CRITICAL por estar num endpoint público; no P2, o log do cartão subiu para CRITICAL (dado de pagamento). O motivo está escrito no relatório, como o catálogo pede.
- **Limites conhecidos** (registrados como ⚠ nos resumos da Fase 3):
  - rotas de negócio públicas (ex.: `DELETE /tasks/<id>`, `POST /pedidos`) continuam sem autenticação, para não quebrar clientes, e ficam como recomendação;
  - no P3, **qualquer pessoa ainda pode assumir uma conta**: `PUT /users/<id>` é público, como no legado, e aceita trocar senha e `role`. O token do login é assinado, mas nenhuma rota o exige. As rotas administrativas não são afetadas, porque usam o `ADMIN_TOKEN`;
  - no P1, dois cadastros simultâneos com o mesmo e-mail ainda podem passar, porque a tabela não tem `UNIQUE`;
  - o gateway de pagamento do P2 continua simulado (cartões com "4" aprovados), agora isolado atrás de uma interface injetável;
  - o CORS continua configurável, com `*` como padrão de desenvolvimento.

---


## D) Como Executar

### Pré-requisitos

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado (`claude --version`)
- Python 3.10+ (projetos 1 e 3) e Node.js 20.12+ com npm (projeto 2)
- `curl` e `lsof` (usados pela validação da Fase 3)

### Executar a skill

A skill já está em `.claude/skills/refactor-arch/` dentro de cada projeto. Rode o Claude Code **a partir da pasta do projeto**, para que ele descubra a skill:

```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch ../reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch ../reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch ../reports/audit-project-3.md"
```

O argumento é opcional. Sem ele (`claude "/refactor-arch"`), o relatório é salvo em `reports/audit-<nome-do-projeto>.md` na raiz do repositório.

Fluxo: a skill imprime a **Fase 1**, imprime e salva o relatório da **Fase 2** e pergunta `Proceed with refactoring (Phase 3)? [y/n]`. Responda `y` para refatorar e validar.

Para rodar de novo sobre o código **original** (legado), restaure o projeto e mantenha a versão atual da skill:

```bash
git restore --source=146e202 --staged --worktree -- code-smells-project/
git restore --source=main --staged --worktree -- code-smells-project/.claude/
```

Use `git restore`, e não `git checkout 146e202 -- <projeto>/`: o `checkout` deixaria os arquivos refatorados misturados com os legados.

Os scripts da skill também podem ser rodados à mão, de dentro da pasta de um projeto:

```bash
bash .claude/skills/refactor-arch/scripts/scan_signals.sh .            # sinais objetivos de anti-patterns
bash .claude/skills/refactor-arch/scripts/scan_signals.sh . --strict   # sai com 1 se sobrar sinal bloqueante
bash .claude/skills/refactor-arch/scripts/check_report.sh ../reports/audit-project-1.md
```

### Validar manualmente que a refatoração funcionou

Ver a seção "Como rodar" do README de cada projeto. Cada servidor ocupa o terminal: suba em um e rode os `curl` em outro. Todos os `cd` partem da raiz do repositório.

**Projeto 1**
```bash
# terminal 1
cd code-smells-project && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ADMIN_TOKEN=dev-token PORT=5055 .venv/bin/python app.py
```
```bash
# terminal 2
curl localhost:5055/health
curl localhost:5055/produtos
curl -H 'X-Admin-Token: dev-token' localhost:5055/relatorios/vendas
```

**Projeto 2**
```bash
# terminal 1
cd ecommerce-api-legacy && npm install
ADMIN_TOKEN=dev-token PORT=3055 npm start
```
```bash
# terminal 2
curl -X POST localhost:3055/api/checkout -H 'Content-Type: application/json' \
  -d '{"usr":"Ana","eml":"ana@x.com","pwd":"segredo","c_id":2,"card":"4111222233334444"}'
curl -H 'X-Admin-Token: dev-token' localhost:3055/api/admin/financial-report
```

**Projeto 3**
```bash
# terminal 1
cd task-manager-api && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py
ADMIN_TOKEN=dev-token PORT=5056 .venv/bin/python app.py
```
```bash
# terminal 2
curl localhost:5056/tasks
curl -H 'X-Admin-Token: dev-token' localhost:5056/reports/summary
```

> No macOS use outra porta que não a 5000 (AirPlay Receiver).
