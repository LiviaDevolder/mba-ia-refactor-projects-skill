# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.13 + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-20

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 5 | LOW: 5

## Findings

### #1 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'` fixo no código; `NotificationService.__init__` define `email_user = 'taskmanager@gmail.com'` e `email_password = 'senha123'` (credenciais SMTP do Gmail) no construtor.
Impact: Qualquer pessoa com acesso ao repositório obtém a chave de assinatura de sessão do Flask e a senha da conta de e-mail; rotação exige alteração de código e deploy.
Recommendation: Mover SECRET_KEY e credenciais SMTP para variáveis de ambiente lidas por um módulo `config` (com `.env.example` sem segredos reais) e injetá-las no serviço (P-01).

### #2 [CRITICAL] Armazenamento inseguro de senha — MD5 sem salt (AP-05)
File: models/user.py:27-32, seed.py:19, seed.py:26, seed.py:33
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara MD5 sem salt; o seed cria usuários com senhas triviais ('1234', 'abcd', 'pass').
Impact: MD5 sem salt é quebrado por rainbow tables em segundos; combinado com o finding #3 (hash devolvido pela API), todas as senhas ficam efetivamente públicas. Está no caminho de login.
Recommendation: Usar hash adaptativo com salt (`werkzeug.security.generate_password_hash` / `check_password_hash`, PBKDF2/scrypt) (P-05).

### #3 [CRITICAL] Exposição do hash de senha nas respostas (AP-06)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password`; esse dict é devolvido por GET /users/<id>, POST /users, PUT /users/<id> e POST /login.
Impact: Severidade elevada de HIGH para CRITICAL: os endpoints são públicos (sem autenticação) e o hash é MD5 sem salt (#2), então qualquer cliente obtém as senhas de todos os usuários iterando ids.
Recommendation: Remover `password` da serialização do User (serializar só campos públicos) (P-06).

### #4 [CRITICAL] Autenticação falsa — token previsível (AP-11)
File: routes/user_routes.py:185-211
Description: POST /login devolve `'token': 'fake-jwt-token-' + str(user.id)`; nenhum endpoint verifica esse token.
Impact: Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação: o token é trivialmente forjável e não protege nada; dá falsa sensação de segurança a clientes.
Recommendation: Gerar token assinado (ex.: itsdangerous/JWT com SECRET_KEY de config) e oferecer verificação reutilizável (decorator) (P-13).

### #5 [CRITICAL] Endpoints destrutivos/administrativos sem autenticação (AP-04)
File: routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/task_routes.py:225-238, routes/report_routes.py:211-223, routes/report_routes.py:12-101
Description: DELETE /users/<id>, DELETE /tasks/<id>, DELETE /categories/<id> e PUT /users/<id> (que aceita `role: 'admin'` e `active`) não têm nenhum decorator/checagem de auth; /reports/summary expõe produtividade e e-mails de todos os usuários.
Impact: Qualquer cliente anônimo pode apagar usuários (com suas tasks), escalar o próprio papel para admin ou desativar contas.
Recommendation: Introduzir decorator de autenticação/autorização baseado no token do #4 e aplicá-lo de forma configurável às rotas destrutivas (P-13).

### #6 [HIGH] Regra de negócio e acesso a dados nas rotas — Fat Controller (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/user_routes.py:42-90, routes/user_routes.py:153-183, routes/report_routes.py:12-101, routes/report_routes.py:103-155
Description: Os handlers fazem validação + consulta ORM direta (`Task.query...`, `db.session.commit()`) + cálculo de domínio (overdue, completion_rate, estatísticas por prioridade) + formatação de resposta; `summary_report` tem ~90 linhas. Não existe camada de controller/service (a pasta `services/` só tem um serviço não usado).
Impact: Regras de negócio não reutilizáveis nem testáveis sem HTTP; qualquer mudança de regra exige editar várias rotas.
Recommendation: Rotas finas (views) → controllers que orquestram → services com regra de negócio; models só com persistência e regras da entidade (P-04).

### #7 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo e `CORS(app)` sem restrição de origens.
Impact: Werkzeug debugger exposto em todas as interfaces = execução remota de código; CORS `*` permite que qualquer site chame a API.
Recommendation: Ler DEBUG/HOST/PORT/CORS_ORIGINS de configuração por ambiente, com debug desligado por padrão e bind local (P-01).

### #8 [HIGH] Integridade referencial quebrada em exclusões (AP-10)
File: routes/report_routes.py:211-223, routes/user_routes.py:140-145, models/task.py:13-14, models/task.py:20-21
Description: DELETE /categories/<id> apaga a categoria sem tratar as tasks que a referenciam (ficam com `category_id` órfão, pois o SQLite não aplica FK por padrão); DELETE /users/<id> apaga tasks manualmente em loop na rota; os relationships não declaram `cascade`/`ondelete`.
Impact: Tasks apontando para categorias inexistentes (`category_name` some, filtros inconsistentes); regra de cascata espalhada pela camada HTTP.
Recommendation: Declarar a política de exclusão no model (cascade em User→Task; desassociar tasks na exclusão de Category) e executar a exclusão numa única transação no service (P-14).

### #9 [HIGH] Acoplamento forte e estado mutável em memória (AP-09 / AP-08)
File: services/notification_service.py:5-10, services/notification_service.py:15-20, services/notification_service.py:31-36, app.py:9-31
Description: `NotificationService` instancia `smtplib.SMTP(...)` dentro de `send_email` e guarda notificações em `self.notifications = []` (lista em memória por instância); `app.py` cria o `app` global em nível de módulo e executa `db.create_all()` no import (sem application factory), e o `seed.py` importa esse app global.
Impact: Impossível testar/trocar o transporte de e-mail ou o banco sem monkeypatch; notificações se perdem a cada restart e não são compartilhadas entre workers; importar `app` tem efeitos colaterais.
Recommendation: Application factory `create_app(config)`; injetar o transporte de e-mail/configuração no serviço e não usar lista em memória como armazenamento (P-16, P-04).

### #10 [MEDIUM] Queries N+1 e contagens redundantes (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-68, routes/report_routes.py:159-164, routes/report_routes.py:15-28, routes/task_routes.py:275-279
Description: GET /tasks faz `User.query.get` e `Category.query.get` por task; GET /users acessa `len(u.tasks)` (lazy load por usuário); summary faz `Task.query.filter_by(user_id=u.id)` por usuário; GET /categories faz `.count()` por categoria; 9 `COUNT` separados por status/prioridade.
Impact: Número de queries cresce linearmente com os dados (1 + 2N em /tasks); latência alta em bases reais.
Recommendation: Usar eager loading (`joinedload`/`selectinload`) e agregações com `GROUP BY` (`func.count`) (P-08).

### #11 [MEDIUM] Validação de entrada ausente, incompleta e duplicada (AP-14)
File: routes/task_routes.py:92-114, routes/task_routes.py:166-184, routes/task_routes.py:260-264, routes/report_routes.py:196-202, routes/report_routes.py:173-180, routes/user_routes.py:61, routes/user_routes.py:102-125, utils/helpers.py:57-108
Description: `priority` não tem tipo validado (`"alta" < 1` → TypeError → 500); `len(data['title'])` com título não-string quebra; `int(priority)`/`int(user_id)` em /tasks/search lança ValueError → 500; PUT /categories usa `data` sem checar `None`; `color` não é validada (existe `is_valid_color` não usado); regex de e-mail copiada em vez de `validate_email`; `process_task_data` (helper completo de validação) nunca é usado; mesmas regras repetidas em create/update.
Impact: Entradas inválidas geram 500 em vez de 400; regras divergentes entre create e update.
Recommendation: Centralizar validação em schemas/validators da camada de controller (reaproveitando a lógica de `process_task_data`) e devolver 400 consistente (P-10).

### #12 [MEDIUM] Error handling inconsistente (AP-15)
File: routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:87-90, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46-49, utils/helpers.py:88
Description: 12 `except:` bare e `try/except` repetido por handler (GET /tasks engole qualquer erro e devolve 500 genérico); não há `@app.errorhandler` central; erros são impressos com `str(e)`.
Impact: Bugs mascarados (inclusive KeyboardInterrupt/SystemExit), respostas de erro sem padrão, diagnóstico difícil.
Recommendation: Exceções de domínio (NotFound, ValidationError, Conflict) lançadas pelos services + error handlers centrais registrados na factory (P-07).

### #13 [MEDIUM] Uso de APIs deprecated (AP-16)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213, routes/task_routes.py:141, routes/task_routes.py:210, utils/helpers.py:103
Description: `datetime.utcnow()` (deprecated no Python 3.12+; runtime 3.13), `Model.query.get(id)` (legacy `Query.get` no SQLAlchemy 2.x / Flask-SQLAlchemy 3.x) e `type(x) == list`.
Impact: DeprecationWarnings hoje e quebra em versões futuras; `Query.get` emite LegacyAPIWarning.
Recommendation: `datetime.now(timezone.utc)` (mantendo valores naive-UTC no banco), `db.session.get(Model, id)` e `isinstance(x, list)` (P-11).

### #14 [MEDIUM] Duplicação de código (AP-18)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-36, routes/report_routes.py:132-135, routes/task_routes.py:17-28, routes/task_routes.py:110, routes/task_routes.py:177, routes/task_routes.py:296, routes/report_routes.py:67, routes/report_routes.py:151
Description: O cálculo de "overdue" (due_date < now e status não final) está copiado em 6 lugares apesar de existir `Task.is_overdue()`; GET /tasks remonta à mão o mesmo dict de `Task.to_dict()`; a lista de status válidos e a fórmula de completion_rate se repetem (existe `calculate_percentage` não usado).
Impact: Uma mudança de regra (ex.: novo status final) precisa ser feita em vários pontos e tende a divergir.
Recommendation: Um único método de domínio (`Task.is_overdue`) + serializers reutilizáveis + constantes compartilhadas (P-12).

### #15 [LOW] Imports não usados e código morto (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, utils/helpers.py:3-7, utils/helpers.py:9-55, services/notification_service.py:4-48, models/task.py:38-48, models/user.py:34-38
Description: `import os, sys, json` (app.py), `json, os, sys, time` (task_routes), `hashlib, json` (user_routes), `format_date, calculate_percentage, json` (report_routes), `json` (task model), `os, json, sys, math, hashlib` (helpers) nunca usados; helpers (`format_date`, `sanitize_string`, `generate_id`, `log_action`...), `NotificationService`, `validate_status`/`validate_priority` e `is_admin` nunca são chamados.
Impact: Ruído, falsa impressão de que validações/serviços existem e estão em uso.
Recommendation: Remover imports e código morto; reaproveitar o que for útil nas novas camadas (P-15).

### #16 [LOW] Magic numbers / strings (AP-19)
File: routes/task_routes.py:96-114, routes/task_routes.py:167-183, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180, app.py:34
Description: Limites 3/200 do título, prioridade 1..5, senha mínima 4, roles `['user','admin','manager']`, janela de 7 dias, prioridade alta `<= 2`, cor `'#000000'`, porta 5000 — enquanto `utils/helpers.py:110-116` já define `VALID_STATUSES`, `MAX_TITLE_LENGTH` etc. sem uso.
Impact: Regras de negócio escondidas e inconsistentes entre arquivos.
Recommendation: Centralizar em constantes de domínio e usá-las nas validações (P-12).

### #17 [LOW] print como mecanismo de log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: Eventos e erros registrados via `print(...)`, inclusive `print(f"ERRO: {str(e)}")`.
Impact: Sem nível, sem destino configurável, sem correlação; perde-se em produção.
Recommendation: Usar `logging` com logger por módulo (P-15).

### #18 [LOW] Nomenclatura ruim (AP-20)
File: routes/task_routes.py:16, routes/user_routes.py:14, routes/report_routes.py:24-28, routes/report_routes.py:161, models/category.py:14, models/user.py:27, seed.py:78
Description: Variáveis `t`, `u`, `c`, `d`, `td`, `p1`..`p5`, `pwd`, `cat` fora de loops triviais; mensagens e identificadores misturando pt/en.
Impact: Legibilidade reduzida.
Recommendation: Nomes descritivos internamente, sem alterar campos do contrato (P-15).

### #19 [LOW] Arquivo `utils/` como depósito de config e validação (AP-20)
File: utils/helpers.py:57-116
Description: `utils/helpers.py` mistura formatação, validação de domínio de task (`process_task_data`) e constantes de configuração de domínio (`VALID_ROLES`, `DEFAULT_COLOR`).
Impact: Nome enganoso; regras de domínio fora da camada de domínio dificultam encontrá-las.
Recommendation: Mover constantes para o domínio e validação para os validators dos controllers (P-15).

================================
Total: 19 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/task.py:15-16, models/user.py:14, models/category.py:11 | `default=datetime.utcnow` | função `utcnow()` própria baseada em `datetime.now(timezone.utc)` |
| models/task.py:52, routes/task_routes.py:31,72,215,285, routes/user_routes.py:172, routes/report_routes.py:35,42,45,71, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74 | `datetime.utcnow()` (Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227, routes/user_routes.py:29,94,136,155, routes/report_routes.py:105,192,213 | `Model.query.get(id)` (SQLAlchemy 2.x legacy) | `db.session.get(Model, id)` |
| routes/task_routes.py:141,210, utils/helpers.py:103 | `type(x) == list` | `isinstance(x, list)` |

## Proposed MVC structure (preview da Fase 3)
```
task-manager-api/
├── app.py                    # entry point: create_app() + run lendo config
├── config.py                 # Config por ambiente (env vars)
├── database.py               # instância db (SQLAlchemy)
├── seed.py                   # seed usando create_app()
├── models/                   # User, Task, Category (persistência + regras da entidade)
├── views/ (routes)           # blueprints finos: path/método → controller
├── controllers/              # parse/validação de request, chama services, monta response
├── services/                 # regra de negócio (tasks, users, categories, reports, notification, auth)
├── validators/ (schemas)     # validação de payloads
├── errors.py                 # exceções de domínio + error handlers centrais
└── utils/                    # helpers genéricos (datas)
```

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
