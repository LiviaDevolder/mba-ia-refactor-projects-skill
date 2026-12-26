# Skill `refactor-arch` — Auditoria e Refatoração Arquitetural Automatizada

Entrega do desafio **"Criação de Skills — Refatoração Arquitetural Automatizada"** do MBA em Engenharia de Software com IA (Full Cycle), módulo *Desenvolvimento de Software e Aplicações com IA*.

Este repositório é um fork de [devfullcycle/mba-ia-refactor-projects-skill](https://github.com/devfullcycle/mba-ia-refactor-projects-skill) e contém:

| Entregável | Onde |
|---|---|
| Skill completa (SKILL.md + 5 arquivos de referência + 2 scripts de verificação) | `*/.claude/skills/refactor-arch/` (cópias idênticas nos 3 projetos) |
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
| Guidelines de arquitetura | `mvc-guidelines.md` | Responsabilidade e dependências permitidas de cada camada, árvores alvo para Flask e Express, **contrato de preservação de comportamento** com regra de prioridade para CRITICAL/HIGH, **remoção de rotas que executam SQL ou código do cliente**, **matriz de autorização** (dono do recurso, senha e privilégio), **exclusão com dependentes**, simulações com falha fechada, regras para projetos já parcialmente organizados |
| Playbook de refatoração | `refactoring-playbook.md` | **17 transformações** (P-01..P-17), cada uma com código antes/depois em Python e/ou Node, ligadas aos IDs do catálogo |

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
5. **Contrato de preservação com exceções de segurança enumeradas, subordinado aos impactos graves.** Corrigir AP-04/AP-06 necessariamente muda respostas (ex.: tirar `senha` do JSON, exigir token). O `mvc-guidelines.md` lista as mudanças permitidas, e a Fase 3 precisa reportá-las em "Contract changes". Desde a v3, a regra de prioridade deixa claro que preservar o contrato nunca justifica manter o impacto de um CRITICAL ou HIGH.
6. **Pausa obrigatória**: a Fase 2 termina com `Proceed with refactoring (Phase 3)? [y/n]` e a instrução de não chamar mais nenhuma ferramenta até a resposta.
7. **Relatório salvo automaticamente** no caminho passado como argumento (`/refactor-arch ../reports/audit-project-1.md`) ou, sem argumento, em `<raiz-git>/reports/audit-<projeto>.md`.
8. **Verificação por script, não por promessa.** O que dá para checar de forma determinística (consistência do relatório, sinais objetivos remanescentes) é checado por script, que devolve erro para a IA corrigir. Ideia tirada do módulo de Skills do curso (script de verificação da skill *next-project-setup*).
9. **Descrição com gatilhos**: o frontmatter segue o formato "o que faz + Use quando... + keywords" (auditar arquitetura, code smells, anti-patterns, refatorar para MVC, legado, God Class, SQL injection), para a skill ser acionada também por pedido em linguagem natural, não só pelo `/refactor-arch`.
10. **Sem invenção de problemas**: evidência incompleta vira finding marcado com `(possível)`, com a dúvida explicada (ideia da skill *critical-review* do curso).
11. **Condições explícitas (conditional details)**: a classificação de arquitetura da Fase 1 decide o caminho da Fase 3 (monolito/God Class → reestruturação completa; parcialmente em camadas → completar as camadas que faltam preservando as existentes; em camadas → só correções pontuais).
12. **Recomendação é compromisso.** A Fase 2 lê as regras da Fase 3 antes de recomendar, e cada recomendação CRITICAL/HIGH é escrita como ações concretas separadas por `;`. A Fase 3 relê o relatório e exige uma prova por ação. "Remover" só está cumprido se a rota responde 404 e o código de apoio sumiu; restringir não conta.
13. **Verificação de impacto, não só de status code.** Na Fase 3, cada finding CRITICAL/HIGH vira uma checagem objetiva. Exemplos: requisição sem token ou com o token de outro usuário, query de órfãos depois do `DELETE`, `grep` no log por cartão. A checagem roda no original (o impacto acontece) e no refatorado (não acontece).
14. **A proteção segue o dado, não a rota** (v5). Um número que um relatório só mostra ao admin não pode sair por `/stats` ou `/health` sem credencial.
15. **Entrada hostil e revisão adversarial dentro da Fase 3** (v5). Números com mínimo e máximo, JSON profundo com 400, erros no idioma da API; no fim, um subagente sem o contexto da sessão ataca o resultado, e o que ele achar é corrigido na mesma execução.
16. **Relatório imutável depois do `y`** (v5). A Fase 3 guarda o hash do relatório e confere no fim.
17. **Integridade sob concorrência** (v6). FKs impostas pelo banco (no SQLite, `PRAGMA foreign_keys` em toda conexão), violação vira 4xx e a Fase 3 dispara exclusões junto com criações.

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
| **Correção do desafio (2ª execução devolvida)**: `PUT /users/<id>` público aceitando `role: admin` e exclusão de produto deixando itens órfãos, apesar de estarem no relatório. A regra da skill de não pôr auth em rotas de negócio e a validação só por status code deixavam o impacto passar | Skill v3: regra de prioridade, matriz de autorização, exclusão com dependentes, verificação de impacto obrigatória na Fase 3 e nova execução nos 3 projetos a partir do legado |
| **Correção do desafio (3ª execução devolvida)**: o relatório recomendava remover o `/admin/query`, mas o código o manteve limitado a um `SELECT`, que ainda lia os hashes de senha. A própria skill mandava preservar a rota, e nada comparava a recomendação com o código | Skill v4: a rota é removida, a Fase 3 confere cada ação recomendada nos CRITICAL/HIGH, e o `scan_signals.sh` acusa SQL recebido do request. Nova execução nos 3 projetos a partir do legado |
| **4ª execução**: o que o code review achou foi corrigido à mão, o relatório foi ajustado ao código e sobraram problemas anotados como conhecidos | Skill v5: essas lições viraram regras gerais (decisões 14 a 16) e nova execução nos 3 projetos a partir do legado, sem edição manual |
| **5ª execução, verificação independente**: no `task-manager-api`, excluir um usuário enquanto se criavam tasks para ele dava 500 e deixava tasks órfãs | Skill v6: a regra de dependentes passou a valer também sob concorrência (decisão 17). O projeto 3 voltou ao legado e a skill rodou de novo nele |
| **2ª execução**: o scanner não pegou `dbPass: "..."` no projeto 2 (o agente incluiu o achado manualmente). Causa: o trecho `["'\]]` do regex é lido de forma diferente pelo grep BSD do macOS (via `xargs`) e pelo GNU grep | Trocado pela forma portátil `[]"']` e testado com o `/usr/bin/grep`; o scanner passou a pegar também o `email_password` do projeto 3 |

---

## C) Resultados

### Como a execução foi feita

Cada projeto foi processado numa **sessão nova do Claude Code** (sem o histórico da conversa em que a skill foi escrita), aberta na pasta do projeto com o comando `/refactor-arch` e uma instrução curta de escopo (seguir o `SKILL.md`, não commitar). Em cada sessão:

1. a skill imprimiu a Fase 1, rodou o `scan_signals.sh`, gerou o relatório da Fase 2 e o validou com o `check_report.sh`;
2. **parou** em `Proceed with refactoring (Phase 3)? [y/n]` e só seguiu depois de uma confirmação digitada por mim em cada sessão;
3. na Fase 3, tirou a baseline do app original, reproduziu o impacto dos findings CRITICAL e HIGH, refatorou, conferiu cada recomendação, testou entrada hostil, passou pela revisão adversarial de um subagente sem contexto e confirmou que o relatório não mudou.

Os projetos 1 e 2 rodaram com a skill v5. O projeto 3 rodou com a v5 e, depois do problema de concorrência achado na verificação, voltou ao legado e rodou de novo com a **v6**, numa sessão nova, com `/refactor-arch ../reports/audit-project-3.md`. A v6 só acrescenta a regra de concorrência em exclusões.

Nos projetos 1 e 2 não passei o caminho do relatório, então a skill salvou `audit-<nome-do-projeto>.md`. Depois **renomeei** os dois para `audit-project-{1,2}.md`, sem mudar o conteúdo (a última linha de cada um ainda cita o nome antigo). O código e os relatórios no repositório são a saída dessas sessões, **sem edição manual**.

**Histórico de execuções**

| Execução | Commit | O que mudou |
|---|---|---|
| 1ª | `c5356d2` | Primeira versão da skill. Um erro de contagem no relatório 3 levou aos scripts de verificação |
| 2ª | `878fcd0` (+ `7777f2d`, correções manuais de um code review) | Skill v2 com `scan_signals.sh` e `check_report.sh`. **Submetida e devolvida pela correção** |
| 3ª | `708d27a` | Skill v3: autorização por operação, exclusão com dependentes e verificação de impacto. **Devolvida pela correção por causa do `/admin/query`** |
| 4ª | `54fdf33` (+ `966c72f`, correções manuais) | Skill v4. Não reenviada: tinha código e relatórios ajustados à mão depois da execução |
| 5ª (atual, projetos 1 e 2) | ver `git log` | Skill v5, a partir do código legado (commit `1d9697a`) |
| 6ª (atual, projeto 3) | ver `git log` | Skill v6, a partir do código legado |

### O que as correções apontaram e como a skill mudou

#### Revisão antes do 3º envio → skill v5

| Onde | Mudança |
|---|---|
| `mvc-guidelines.md` §3.1 | A proteção segue o dado: estatísticas, contadores e health não entregam sem credencial o que é protegido em outra rota |
| `mvc-guidelines.md` §3.5 e §3.6 | Entrada hostil (limites de domínio, sem `Infinity`/`NaN`, JSON profundo, erros no idioma da API) e banco criado pelo código original continua autenticando |
| `SKILL.md`, Fase 3 | Testes de entrada hostil, revisão adversarial obrigatória e relatório imutável |

#### Segunda devolução → skill v4

O relatório do `code-smells-project` recomendava remover o `POST /admin/query`, mas a refatoração manteve a rota executando qualquer `SELECT` do body, e por ela ainda dava para ler o hash das senhas. A causa estava na skill: o `mvc-guidelines.md` e o P-13 mandavam preservar o endpoint, e a Fase 3 não comparava a recomendação com o que foi feito.

| Onde | Mudança |
|---|---|
| `mvc-guidelines.md` §3.4 | **Rota que executa SQL ou código do cliente é removida**, com todo o código de apoio, sem flag, allowlist ou substituto. Responde 404 com ou sem credencial |
| `refactoring-playbook.md` P-13 | Começa por "Primeiro, remova o que não se protege". O exemplo que protegia o `/admin/query` saiu |
| `anti-patterns-catalog.md` AP-02 | A recomendação para SQL vindo do cliente é sempre remover a rota |
| `report-template.md` | Recomendação CRITICAL/HIGH é compromisso: ações concretas, sem alternativas em aberto e coerentes com as guidelines |
| `SKILL.md`, Fase 3 | Passo novo, **"Confira as recomendações"**: relê o relatório, separa cada recomendação CRITICAL/HIGH em ações e exige uma prova por ação. Se uma ficou parcial, a Fase 3 não terminou |
| `scan_signals.sh` | Sinal bloqueante novo para SQL recebido do request. Reprova o código da 3ª execução |

Resultado: `POST /admin/query` responde 404 sem credencial, com token de admin e com `ADMIN_TOKEN`, e não resta nenhuma referência à rota no projeto.

#### Primeira devolução → skill v3

A correção encontrou dois problemas graves do relatório que continuavam acontecendo no código gerado. No `task-manager-api`, o `PUT /users/<id>` seguia público e aceitava `role: "admin"`. No `code-smells-project`, excluir um produto deixava itens de pedido órfãos. A causa estava na própria skill: o `mvc-guidelines.md` mandava **não** pôr autenticação em rotas de negócio, para não quebrar clientes, e a Fase 3 só conferia status codes, não se o impacto tinha sumido.

Mudanças da v3, mantidas na v4:

| Onde | Mudança |
|---|---|
| `mvc-guidelines.md` §3 | **Regra de prioridade**: preservar o contrato nunca justifica manter o impacto de um CRITICAL ou HIGH. A mudança de contrato necessária é feita e listada |
| `mvc-guidelines.md` §3.1 | **Autorização por tipo de operação**. Leitura pública continua pública. Alterar a própria conta (inclusive **senha**) ou agir em nome de um usuário exige token do próprio usuário ou admin. Mudar `role`/`active` e operações administrativas são só para admin. O cadastro não aceita `role` de quem não é admin |
| `mvc-guidelines.md` §3.2 | **Exclusão com dependentes**: antes de mudar um `DELETE`, a skill lista quem referencia a entidade (inclusive colunas `<x>_id` sem FK). Cada dependente recebe cascata, soft delete (quando o histórico precisa sobreviver) ou 409. Nunca fica órfão |
| `mvc-guidelines.md` §3.3 | **Simulações de segurança** (pagamento aprovado pelo prefixo do cartão) só rodam com configuração explícita de desenvolvimento. Sem ela, falha fechada |
| `refactoring-playbook.md` | P-13 ganhou `require_user`, checagem de dono e bloqueio de troca de senha e de privilégio. P-14 ganhou soft delete e a query de órfãos. P-17 (novo) isola o gateway simulado. P-10 ganhou limites de entrada |
| `SKILL.md`, Fase 3 | **Verificação de impacto** obrigatória: cada CRITICAL/HIGH vira uma checagem objetiva, executada no original (o impacto acontece) e no refatorado (não acontece). Para CRITICAL/HIGH não há "⚠ parcial": se o impacto continua, a Fase 3 não terminou |
| `anti-patterns-catalog.md` | Sinais novos: rota que troca senha ou `role` de qualquer usuário, cadastro que aceita `role`, escrita em nome de outro usuário e `DELETE` com referências sem FK |
| Checklist (§5) | Lições do code review da 2ª execução: inteiros até 64 bits, floats finitos, 4xx do framework preservados, `.env` carregado, e-mail que não derruba a requisição, sem código morto |

### Resumo das auditorias

| Projeto | Stack detectada | Arquitetura detectada | Arquivos / LOC | Endpoints | CRITICAL | HIGH | MEDIUM | LOW | Total |
|---|---|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | Python + Flask 3.1.1 (SQLite cru) | Monolítica / flat | 4 / ~780 | 19 | 7 | 6 | 3 | 4 | **20** |
| 2 — ecommerce-api-legacy | Node.js + Express 4.22.1 (SQLite em memória) | God Class | 3 / ~180 | 3 | 7 | 5 | 3 | 4 | **19** |
| 3 — task-manager-api | Python + Flask 3.0.0 (Flask-SQLAlchemy) | Parcialmente em camadas | 15 / ~1158 | 22 | 5 | 4 | 5 | 4 | **18** |

Relatórios completos: [`reports/audit-project-1.md`](reports/audit-project-1.md), [`reports/audit-project-2.md`](reports/audit-project-2.md), [`reports/audit-project-3.md`](reports/audit-project-3.md). Os três passam no `check_report.sh`.

- **APIs deprecated:** projeto 3: `datetime.utcnow()` e `Model.query.get()`. Projetos 1 e 2: a skill declarou que não há nenhuma.

### Verificação de impacto (CRITICAL/HIGH)

Cada sessão reportou **13/13 (P1), 12/12 (P2) e 9/9 (P3)** impactos eliminados. A revisão adversarial de cada sessão achou e corrigiu 7, 6 e 5 problemas. Depois, fora das sessões, um subagente sem contexto conferiu por execução, em clone limpo, cada ação de cada recomendação CRITICAL e HIGH.

| Projeto | Impacto | Original | Refatorado |
|---|---|---|---|
| 1 | `POST /admin/query` executando SQL do body | 200 | **404**, com ou sem credencial |
| 1 | Login com `' OR '1'='1' --` | entra | 401 |
| 1 | Excluir produto com pedido | itens órfãos | soft delete, 0 órfãos |
| 1 | Rotas administrativas, pedido em nome de outro | abertas | 401 sem token, 403 sem permissão |
| 2 | Relatório financeiro e exclusão de usuário | públicos | 401 / 403 |
| 2 | Cartão `4...` aprovado em qualquer ambiente | 200 | 503 sem `PAYMENT_GATEWAY=simulated` |
| 2 | Checkout em e-mail alheio com senha errada | 200 | 401 |
| 2 | Número do cartão e chave no log | no log | só os 4 últimos dígitos |
| 3 | `PUT /users/<id> {"role":"admin"}` anônimo | 200 | 401 (403 para usuário comum) |
| 3 | Hash de senha nas respostas, token `fake-jwt-token-<id>` | expostos | sem hash, token assinado |
| 3 | `GET /tasks`, `/tasks/stats`, `/reports/summary`, `/users` anônimos | 200 | 401 |

No projeto 3 repeti, depois da v6, o teste que antes falhava (exclusão de usuário e de categoria junto com criações de task): nenhum 500 e 0 órfãs.

A verificação independente do projeto 3 achou um caso que ficou no código: numa conta que ainda tem a senha em MD5 (banco criado pelo código original), um login feito ao mesmo tempo que a troca de senha pode regravar a senha antiga.

### Antes × depois

**Projeto 1 — code-smells-project** (monolítico → MVC completo em `src/`)
```
ANTES                          DEPOIS
app.py        (rotas+admin)    app.py                    entry point: create_app() + run(HOST/PORT/DEBUG da config)
controllers.py                 src/app.py                composition root
models.py     (God File)       src/config/settings.py    variáveis de ambiente (.env via python-dotenv)
database.py   (conexão global) src/database.py           conexão por request, transacao(), schema, migração de senhas, seed
                               src/models/               relatorio, produto (soft delete), usuario, pedido, sistema
                               src/controllers/          produto, usuario (com login), pedido, relatorio, sistema
                               src/views/                Blueprints por domínio
                               src/services/             notification_service, token_service (itsdangerous)
                               src/middlewares/          auth (exigir_usuario/exigir_admin), error_handler
                               src/utils/                constants, errors, validators
```

**Projeto 2 — ecommerce-api-legacy** (God Class → MVC com async/await)
```
ANTES                          DEPOIS
src/app.js                     src/server.js             entry point (npm start)
src/AppManager.js (God Class)  src/app.js                composition root createApp (DI)
src/utils.js  (config+estado)  src/config/index.js       variáveis de ambiente e .env
                               src/database/             connection.js (fila única + transaction), schema.js (FKs, índice único, deleted_at), seed.js
                               src/models/               user, course, enrollment, payment, auditLog
                               src/controllers/          checkout, report, user
                               src/routes/               checkout, report, user
                               src/services/             paymentGateway (simulado ou falha fechada), passwordHasher (scrypt), attemptLimiter
                               src/middlewares/          auth (requireAdmin), errorHandler
                               src/utils/                asyncHandler, constants, errors, logger, validators
```

**Projeto 3 — task-manager-api** (parcialmente organizado → camadas completas em `src/`)
```
ANTES                          DEPOIS
app.py  (config hardcoded)     app.py                    entry point
models/  (MD5, to_dict c/ pw)  src/app.py                composition root create_app
routes/  (regra + ORM)         src/config/               variáveis de ambiente        ← NOVO
services/notification_service  src/database.py           SQLAlchemy com FKs ligadas
utils/helpers.py               src/models/               scrypt, to_dict sem senha
seed.py                        src/controllers/          auth, task, user, category, report  ← NOVO
                               src/routes/               blueprints finos (mesmos paths)
                               src/middlewares/          auth, error_handler          ← NOVO
                               src/utils/                validators, constants, errors, clock
                               (notification_service removido: código não usado)
```

### Mudanças de contrato intencionais (segurança)

| Projeto | Mudança |
|---|---|
| 1 | **`POST /admin/query` removida (404).** Usuários, pedidos, relatório, reset e escrita de produtos exigem token (401/403); quem não é admin vê só os próprios pedidos. Login ganha `token`. `senha`, `secret_key`, `db_path` e `debug` saem das respostas; contagens do `/health` só para admin. `tipo` no cadastro só de admin; e-mail repetido 409. Novos limites de validação; pedido inexistente 404. `DELETE` de produto vira soft delete. Bind `127.0.0.1`, debug e CORS desligados, usuários de exemplo só com `SEED_DATABASE=true` |
| 2 | Relatório e `DELETE` exigem `ADMIN_TOKEN`. Checkout em e-mail existente exige a senha (401; conta desativada 403; 429 após 5 erros). Conta nova exige `pwd`. Sem `PAYMENT_GATEWAY=simulated`, 503. `DELETE` vira soft delete. Validação de formato e tamanho (400/413). Bind `127.0.0.1` |
| 3 | Tudo exige credencial, exceto `/`, `/health`, `/login`, cadastro e `GET /categories`; usuário comum só vê e altera as próprias tasks. `role`/`active` só admin; troca da própria senha exige `current_password`. `password` sai das respostas; `task_count` só para admin. Token assinado que expira em 8 h. Novos limites de validação; 404/405 em JSON; corrida de integridade responde 409; no boot, referências órfãs antigas viram `NULL`. As variáveis de ambiente são exportadas no shell (ver `.env.example`) |

Um banco criado pelo código original continua autenticando: no P1 as senhas são convertidas no boot e os usuários existentes são mantidos (inclusive o admin de exemplo, se existir); no P3 cada senha MD5 é convertida no primeiro login.

### Checklist de validação

| Item | P1 | P2 | P3 |
|---|---|---|---|
| **Fase 1** — Linguagem detectada corretamente | ✅ Python | ✅ JavaScript (Node) | ✅ Python |
| Framework detectado corretamente | ✅ Flask 3.1.1 | ✅ Express 4.22.1 | ✅ Flask 3.0.0 |
| Domínio da aplicação descrito corretamente | ✅ E-commerce | ✅ LMS com checkout | ✅ Task Manager |
| Número de arquivos analisados condiz com a realidade | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2** — Relatório segue o template | ✅ | ✅ | ✅ |
| Cada finding tem arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Findings ordenados por severidade | ✅ | ✅ | ✅ |
| Mínimo de 5 findings | ✅ 20 | ✅ 19 | ✅ 18 |
| Detecção de APIs deprecated (se aplicável) | ✅ (nenhuma) | ✅ (nenhuma) | ✅ |
| Skill pausa e pede confirmação antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3** — Estrutura de diretórios segue MVC | ✅ | ✅ | ✅ |
| Configuração extraída para módulo de config | ✅ | ✅ | ✅ |
| Models criados para abstrair dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ `src/views/` | ✅ `src/routes/` | ✅ `src/routes/` |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ `app.py` | ✅ `src/server.js` | ✅ `app.py` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem corretamente | ✅ 18/18 (`/admin/query` removido de propósito) | ✅ 3/3 | ✅ 22/22 |

### Logs de execução após a refatoração

Trechos das chamadas que fiz em clone limpo (status HTTP):

```
P1  POST /admin/query (anônimo | ADMIN_TOKEN)        404 | 404
    POST /login ' OR '1'='1' --                      401
    POST /login admin de exemplo                     200
    POST /pedidos                                    201
    DELETE /produtos/1 (anônimo | admin)             401 | 200, depois GET 404, 0 órfãos
    POST /produtos preco 1e308                       400
    POST /login com 100 mil "["                      400
P2  checkout sem gateway                             503
    checkout simulado | e-mail existente, senha errada   200 | 401
    GET financial-report (sem | errado | certo)      401 | 403 | 200
    DELETE /api/users/1 (sem | com token)            401 | 200
    número do cartão ou pk_live no log               0 linhas
P3  PUT /users/2 {"role":"admin"} anônimo            401
    GET /tasks, /tasks/stats, /reports/summary, /users anônimos   401
    GET /categories anônimo                          200
    POST /login com 100 mil "["                      400 "JSON inválido"
    POST /login sem Content-Type JSON                415 "Envie o corpo como application/json"
```

### Observações sobre o comportamento em stacks diferentes

- **Monolito Python (P1)**: reestruturação completa em `src/`, com soft delete de produto para preservar o histórico de pedidos.
- **Node/Express (P2)**: transformações próprias do ecossistema (Promises sobre o `sqlite3` com fila e transação, `asyncHandler`, `crypto.scrypt`). O pagamento continua simulado em desenvolvimento: não há gateway real para integrar.
- **Projeto parcialmente organizado (P3)**: a skill reorganizou as camadas em `src/`, aproveitando os modelos e rotas que já existiam.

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
git restore --source=1d9697a --staged --worktree -- code-smells-project/
git restore --source=main --staged --worktree -- code-smells-project/.claude/
```

Use `git restore`, e não `git checkout 1d9697a -- <projeto>/`: o `checkout` deixaria os arquivos refatorados misturados com os legados.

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
SEED_DATABASE=true ADMIN_TOKEN=dev-token PORT=5055 .venv/bin/python app.py
```
```bash
# terminal 2
curl localhost:5055/health
curl localhost:5055/produtos
curl -H 'X-Admin-Token: dev-token' localhost:5055/relatorios/vendas
# a rota que executava SQL foi removida: 404
curl -X POST localhost:5055/admin/query -H 'X-Admin-Token: dev-token' -H 'Content-Type: application/json' -d '{"sql":"SELECT 1"}'
# token de usuário: POST /login devolve token
curl -X POST localhost:5055/login -H 'Content-Type: application/json' -d '{"email":"joao@email.com","senha":"123456"}'
```

**Projeto 2**
```bash
# terminal 1
cd ecommerce-api-legacy && npm install
SEED_DATABASE=true ADMIN_TOKEN=dev-token PAYMENT_GATEWAY=simulated PORT=3055 npm start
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
curl -H 'X-Admin-Token: dev-token' localhost:5056/tasks
curl -H 'X-Admin-Token: dev-token' localhost:5056/reports/summary
# PUT /users/<id> e GET /users sem token agora são 401
curl -X PUT localhost:5056/users/2 -H 'Content-Type: application/json' -d '{"role":"admin"}'
```

> No macOS use outra porta que não a 5000 (AirPlay Receiver).
