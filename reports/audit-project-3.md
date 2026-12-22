# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.13 + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.1)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 3 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Endpoints destrutivos e de alteração de privilégio sem autenticação (AP-04)
File: routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/task_routes.py:225-238, routes/report_routes.py:211-223, routes/user_routes.py:10-25, routes/report_routes.py:103-155
Description: Nenhuma rota tem decorator/middleware de autenticação. `POST /users` aceita `role` do body (`role = data.get('role', 'user')`, linha 52; `'admin'` é aceito na linha 71), permitindo auto-cadastro como admin. `PUT /users/<id>` altera `password`, `role` e `active` de qualquer usuário (linhas 114-125). `DELETE /users/<id>`, `DELETE /tasks/<id>` e `DELETE /categories/<id>` apagam dados de qualquer pessoa. `GET /users` e `GET /reports/user/<id>` listam e-mails de todos os usuários publicamente.
Impact: Qualquer cliente anônimo promove a si mesmo a admin, troca a senha de terceiros (tomada de conta), desativa usuários e apaga dados.
Recommendation: Autenticação real com verificação de token num middleware/decorator; restringir `role`/`active` e DELETE de usuários a admin; usuário comum só altera o próprio cadastro; ignorar `role` no cadastro público (P-13).

### #2 [CRITICAL] Hash de senha exposto nas respostas da API (AP-06)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password` (linha 21) e é devolvido por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`. Severidade elevada de HIGH para CRITICAL: está no caminho de autenticação (login) e exposto sem autenticação, e o hash é MD5 sem salt (#3), trivialmente reversível.
Impact: Qualquer cliente anônimo obtém o hash de senha de qualquer usuário e recupera a senha em segundos com rainbow tables.
Recommendation: Remover `password` da serialização (to_dict público sem campos sensíveis) (P-06).

### #3 [CRITICAL] Senhas armazenadas com MD5 sem salt (AP-05)
File: models/user.py:3, models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara com o mesmo MD5 sem salt.
Impact: Vazamento do banco (ou da API, ver #2) revela as senhas; senhas iguais geram hashes iguais.
Recommendation: Usar `werkzeug.security.generate_password_hash`/`check_password_hash` (scrypt/pbkdf2 com salt) (P-05).

### #4 [CRITICAL] Autenticação falsa: token previsível e nunca verificado (AP-11)
File: routes/user_routes.py:207-211
Description: O login devolve `'token': 'fake-jwt-token-' + str(user.id)` e nenhuma rota lê ou valida esse token. Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação.
Impact: O token é forjável por qualquer pessoa que saiba um id; na prática não existe controle de acesso, o que torna #1 explorável sem sequer fazer login.
Recommendation: Emitir token assinado (ex.: `itsdangerous`/JWT com `SECRET_KEY` vindo do ambiente) com expiração e verificá-lo num decorator de autenticação (P-13).

### #5 [CRITICAL] Credenciais e segredos hardcoded no código (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'`; `NotificationService` tem `self.email_user = 'taskmanager@gmail.com'` e `self.email_password = 'senha123'` (SMTP).
Impact: Qualquer pessoa com acesso ao repositório obtém a chave de assinatura de sessão/token e a senha do SMTP; rotação exige deploy.
Recommendation: Ler `SECRET_KEY`, `DATABASE_URL` e credenciais SMTP de variáveis de ambiente (`python-dotenv` já está no manifesto) num módulo `config`, com `.env.example` sem segredos (P-01).

### #6 [HIGH] Configuração insegura de execução: debug, bind 0.0.0.0 e CORS aberto (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` com porta fixa e `CORS(app)` sem restrição de origens.
Impact: O debugger do Werkzeug exposto na rede permite execução remota de código; qualquer origem pode chamar a API pelo navegador; a porta 5000 colide com o AirPlay no macOS.
Recommendation: `DEBUG`, `HOST`, `PORT` e `CORS_ORIGINS` vindos da configuração, com padrão seguro (debug desligado, 127.0.0.1) (P-01).

### #7 [HIGH] Regra de negócio e acesso a dados nas rotas (Fat Controller) (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:153-183, routes/user_routes.py:140-145
Description: Handlers de 50-90 linhas fazem validação, consultas `Task.query...`/`User.query...`, cálculo de "overdue", estatísticas de produtividade e montagem manual do JSON (ex.: `summary_report` com 90 linhas e 15 consultas); `delete_user` apaga as tasks do usuário num laço dentro da rota, regra de integridade que deveria estar no model.
Impact: Regra de domínio impossível de testar sem HTTP, espalhada por 3 blueprints; qualquer mudança (ex.: o que é "atrasada") exige editar várias rotas.
Recommendation: Rotas finas que chamam controllers; regras e consultas em services/models (`Task.is_overdue`, serviço de relatórios) (P-04).

### #8 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: routes/task_routes.py:2-5, routes/user_routes.py:2-4, routes/report_routes.py:2-5, services/notification_service.py:15
Description: As rotas importam `db` e os models diretamente e operam a sessão do ORM; `NotificationService.send_email` instancia `smtplib.SMTP(self.email_host, self.email_port)` dentro do método de negócio.
Impact: Não há como substituir banco ou SMTP em testes sem monkeypatch; camada HTTP depende da camada de persistência.
Recommendation: Composition root (`create_app`) que cria os serviços e injeta dependências; cliente de e-mail recebido pelo construtor (P-04).

### #9 [MEDIUM] Validação de entrada ausente, incompleta e duplicada (AP-14)
File: routes/task_routes.py:113, routes/task_routes.py:166-170, routes/task_routes.py:182, routes/task_routes.py:260-264, routes/report_routes.py:196-197, routes/report_routes.py:180, routes/user_routes.py:102-103, routes/user_routes.py:124-125, utils/helpers.py:57-108
Description: `priority < 1` com `priority` string gera `TypeError` (500); `len(data['title'])` com `title: null` gera `TypeError`; `int(priority)`/`int(user_id)` na busca geram `ValueError` (500) para valor não numérico; `update_category` faz `'name' in data` sem checar `data is None`; `color` não é validada (o helper `is_valid_color` existe e não é usado); `name` vazio e `active` não booleano são aceitos no PUT de usuário. `process_task_data` (helpers) implementa a validação completa de task e nunca é chamado.
Impact: Entradas inválidas viram 500 em vez de 400; dados inconsistentes gravados no banco; regras divergentes entre create e update.
Recommendation: Validação centralizada por entidade (schemas marshmallow, já no manifesto, ou validadores únicos) usada em create e update (P-10).

### #10 [MEDIUM] Error handling inconsistente e sem handler central (AP-15)
File: routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88, app.py:9-31
Description: 12 `except:` bare; `get_tasks` engole qualquer exceção como `{'error': 'Erro interno'}`; cada rota repete `try/commit/rollback`; não há `@app.errorhandler`, então os 500 de #9 saem como HTML do Werkzeug em vez de JSON.
Impact: Erros mascarados (inclusive `KeyboardInterrupt`/`SystemExit`), formato de erro inconsistente para o cliente, depuração difícil.
Recommendation: Exceções de domínio (`NotFound`, `ValidationError`) e handlers centrais que devolvem JSON; `except` específico (P-07).

### #11 [MEDIUM] Queries N+1 e contagens repetidas (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:53-56, routes/report_routes.py:159-163, routes/task_routes.py:275-281, routes/report_routes.py:15-30
Description: `GET /tasks` faz `User.query.get` e `Category.query.get` por task; `GET /users` faz lazy load de `u.tasks` por usuário; o relatório faz `Task.query.filter_by(user_id=u.id)` por usuário; `GET /categories` faz um `count()` por categoria; `task_stats` e `summary_report` fazem 5-10 `COUNT` separados mais um `Task.query.all()`.
Impact: Número de queries cresce linearmente com os dados (2N+1 em `GET /tasks`); latência alta em bases maiores.
Recommendation: `joinedload`/`selectinload` para relacionamentos e `GROUP BY` para contagens (P-08).

### #12 [MEDIUM] Duplicação da regra de "overdue", serialização e listas de valores válidos (AP-18)
File: routes/task_routes.py:30-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:171-180, routes/report_routes.py:33-36, routes/report_routes.py:132-135, models/task.py:50-60, routes/task_routes.py:17-28, routes/user_routes.py:162-169, routes/task_routes.py:110, routes/task_routes.py:177, models/task.py:39, utils/helpers.py:75, routes/user_routes.py:61, routes/user_routes.py:106, routes/task_routes.py:140-144, routes/task_routes.py:209-213
Description: O cálculo "atrasada" está copiado em 6 lugares embora exista `Task.is_overdue()`; o mapeamento task→dict é refeito à mão em vez de `Task.to_dict()`; a lista de status válidos aparece 4 vezes (além de `VALID_STATUSES`), a regex de e-mail 2 vezes e a conversão de `tags` 2 vezes.
Impact: Correções precisam ser replicadas em vários pontos e divergem com o tempo.
Recommendation: Uma única fonte para regras (`Task.is_overdue`, constantes de domínio, serializador) reutilizada por todas as camadas (P-12).

### #13 [MEDIUM] Uso de APIs deprecated/legadas (AP-16)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:215, routes/task_routes.py:227, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/report_routes.py:35, routes/report_routes.py:105, routes/report_routes.py:192, routes/report_routes.py:213, routes/task_routes.py:141, routes/task_routes.py:210, utils/helpers.py:103
Description: `datetime.utcnow()` (deprecated desde Python 3.12; o ambiente usa 3.13) em defaults de coluna e cálculos; `Model.query.get(id)` é a API `Query.get` legada no SQLAlchemy 2.x (emite `LegacyAPIWarning`). `type(tags) == list` é só idioma antigo (não deprecated). Lista completa na tabela abaixo.
Impact: `DeprecationWarning` em runtime e quebra futura ao atualizar Python/SQLAlchemy; datetimes "naive" ambíguos.
Recommendation: `datetime.now(timezone.utc)`, `db.session.get(Model, id)` e `isinstance(x, list)` (P-11).

### #14 [MEDIUM] Estado mutável em memória no serviço de notificação (AP-08)
File: services/notification_service.py:6, services/notification_service.py:31-36, services/notification_service.py:43-48
Description: `self.notifications = []` é usado como "banco" de notificações em memória. Severidade rebaixada de HIGH para MEDIUM: o serviço não é importado por nenhuma rota hoje (não alcançável pela API).
Impact: Se ligado à API, perde dados a cada restart e diverge entre workers/threads.
Recommendation: Persistir notificações ou remover o estado; serviço sem estado com dependências injetadas (P-16).

### #15 [LOW] Imports não usados e código morto (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, utils/helpers.py:2-7, utils/helpers.py:9-108, models/task.py:38-60, models/user.py:34-38, services/notification_service.py:1-48
Description: `import os, sys, json, datetime` (só `datetime` é usado), `import json, os, sys, time`, `import hashlib, json, re` (só `re`), `format_date, calculate_percentage` e `json` não usados; todas as funções de `utils/helpers.py`, `Task.validate_status/validate_priority/is_overdue`, `User.is_admin` e `NotificationService` nunca são chamados.
Impact: Ruído e falsa impressão de que validações/regras existem e estão ativas.
Recommendation: Remover imports mortos; reutilizar ou remover os helpers e métodos não usados (P-15).

### #16 [LOW] print como mecanismo de log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: `print(f"Task criada: ...")`, `print(f"ERRO: {str(e)}")` etc. em código de aplicação (os `print` de `seed.py` são de script CLI e não entram aqui).
Impact: Sem nível, sem destino configurável; mensagens de exceção vão para stdout sem controle.
Recommendation: `logging` (logger por módulo) (P-15).

### #17 [LOW] Magic numbers e strings de regra de negócio (AP-19)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:113, routes/task_routes.py:167, routes/task_routes.py:169, routes/task_routes.py:182, routes/user_routes.py:64, routes/user_routes.py:115, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180, app.py:34
Description: Limites `3`/`200` do título, faixa de prioridade `1`..`5`, senha mínima `4`, janela de `7` dias, "alta prioridade" `<= 2`, cor `'#000000'` e porta `5000` literais, embora `utils/helpers.py:110-116` defina constantes equivalentes (não usadas).
Impact: Regras implícitas, fáceis de divergir entre create/update.
Recommendation: Constantes de domínio nomeadas num único módulo (P-12).

### #18 [LOW] Nomenclatura pouco descritiva (AP-20)
File: routes/task_routes.py:16, routes/user_routes.py:14, routes/report_routes.py:24-28, routes/report_routes.py:161, models/category.py:14
Description: Variáveis `t`, `u`, `c`, `d` e `p1`..`p5` em blocos longos de lógica de negócio.
Impact: Legibilidade reduzida nos handlers mais extensos.
Recommendation: Nomes descritivos internamente, sem mudar o contrato JSON (P-15).

================================
Total: 18 findings
================================
```

> **Correção (Fase 3, baseline):** o finding original "#7 [HIGH] Integridade referencial quebrada ao apagar categoria (AP-10)" foi removido. A verificação no código original mostrou que o SQLAlchemy já anula `tasks.category_id` ao apagar a categoria (query de órfãos = 0), então o impacto descrito não acontece. A cascata manual de tasks em `DELETE /users/<id>` (routes/user_routes.py:140-145) é tratada dentro do finding de Fat Controller.

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/task.py:15-16, models/user.py:14, models/category.py:11 | `default=datetime.utcnow` (deprecated no Python ≥ 3.12) | `default=lambda: datetime.now(timezone.utc)` |
| models/task.py:52, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-74 | `datetime.utcnow()` (deprecated no Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `Model.query.get(id)` (legacy `Query.get`, SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| routes/task_routes.py:141, routes/task_routes.py:210, utils/helpers.py:103 | `type(x) == list` (idioma antigo, não deprecated) | `isinstance(x, list)` |

## Proposed MVC structure (preview da Fase 3)
Classificação: parcialmente em camadas — preservar `models/`, `routes/`, `services/`, `utils/` e criar só o que falta.
```
task-manager-api/
├── app.py                 # entry point fino: create_app() + run com config
├── config.py              # Settings a partir do ambiente (.env)
├── database.py            # instância db + habilita FKs no SQLite
├── models/                # Task, User, Category (+ is_overdue, to_dict sem password, hash seguro, cascade)
├── controllers/           # task_controller, user_controller, category_controller, report_controller
├── services/              # auth_service (token assinado), report_service, notification_service (DI)
├── routes/                # blueprints finos (mesmos paths/métodos)
├── middlewares/           # auth (require_auth/require_admin), error_handlers
├── utils/                 # validators e constantes de domínio
└── seed.py
```

Phase 2 complete. Report saved to ../reports/audit-project-3.md.
Proceed with refactoring (Phase 3)? [y/n]
