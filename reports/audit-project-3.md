# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.x + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-20

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Armazenamento inseguro de senha — MD5 sem salt (AP-05)
File: models/user.py:3, models/user.py:29, models/user.py:32, seed.py:19, seed.py:26, seed.py:33
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara com o mesmo MD5 sem salt; é o caminho usado por `POST /login` (routes/user_routes.py:201). O seed grava senhas triviais ('1234', 'abcd', 'pass') com esse hash.
Impact: Hashes MD5 sem salt são revertidos instantaneamente por rainbow tables/força bruta; um vazamento do banco (ou das respostas, ver #2) expõe a senha de todos os usuários.
Recommendation: Trocar por hash forte com salt (`werkzeug.security.generate_password_hash`/`check_password_hash`) e regravar o seed com o hash das mesmas senhas de exemplo (P-05).

### #2 [CRITICAL] Hash de senha exposto nas respostas da API, inclusive no login (AP-06)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password` (linha 21) e é devolvido por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e pela resposta de `POST /login`. Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação e em endpoints sem autenticação.
Impact: Qualquer cliente obtém o hash MD5 (reversível, ver #1) de qualquer usuário apenas listando por id.
Recommendation: Remover `password` da serialização (`to_dict` seguro) (P-06).

### #3 [CRITICAL] Credenciais e segredos hardcoded (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `app.config['SECRET_KEY'] = 'super-secret-key-123'` e, no `NotificationService.__init__`, `email_user = 'taskmanager@gmail.com'` / `email_password = 'senha123'` com host/porta SMTP literais.
Impact: Quem lê o repositório obtém a chave de assinatura do Flask e a senha da conta SMTP; rotação exige alteração de código e deploy.
Recommendation: Mover para `config/settings.py` lendo variáveis de ambiente (`SECRET_KEY`, `SMTP_*`), com `.env.example` sem segredos reais (P-01).

### #4 [CRITICAL] Endpoints destrutivos e administrativos sem autenticação (AP-04)
File: routes/user_routes.py:134-151, routes/report_routes.py:211-223, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:119-122, routes/task_routes.py:225-238
Description: Não existe nenhum decorator/middleware de autenticação no projeto. `DELETE /users/<id>` apaga o usuário e todas as suas tasks; `DELETE /categories/<id>` remove categorias; `GET /reports/summary` e `GET /reports/user/<id>` expõem produtividade e e-mail de todos os usuários; `PUT /users/<id>` aceita `role: 'admin'` de qualquer cliente (escalonamento de privilégio); `DELETE /tasks/<id>` também é público.
Impact: Qualquer pessoa com acesso à rede pode apagar contas/categorias, ler relatórios administrativos e promover-se a admin.
Recommendation: Proteger os endpoints administrativos (`DELETE /users/<id>`, `DELETE /categories/<id>`, `GET /reports/*`) com `require_admin` (token `ADMIN_TOKEN` da config). Para CRUD de negócio (`DELETE /tasks/<id>`, troca de `role` em `PUT /users/<id>`) recomenda-se autenticação de usuário real, fora do escopo desta refatoração para não quebrar clientes (P-13).

### #5 [HIGH] Autenticação falsa — token previsível (AP-11)
File: routes/user_routes.py:207-211
Description: `POST /login` devolve `'token': 'fake-jwt-token-' + str(user.id)`; o token não é assinado nem verificado em lugar nenhum.
Impact: Token trivialmente forjável para qualquer usuário; dá falsa sensação de autenticação aos clientes.
Recommendation: Emitir token assinado (itsdangerous/HMAC com `SECRET_KEY` da config) no mesmo campo `token` (P-13).

### #6 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` com debug ligado, bind em todas as interfaces e porta fixa; `CORS(app)` sem restrição de origens.
Impact: O debugger do Werkzeug exposto na rede permite execução remota de código; CORS aberto permite que qualquer site chame a API a partir do navegador da vítima.
Recommendation: Ler `DEBUG` (padrão false), `HOST`, `PORT` (padrão 5000) e `CORS_ORIGINS` da config (P-01).

### #7 [HIGH] Regra de negócio e acesso a dados nas rotas — Fat Controller (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:240-299, routes/user_routes.py:42-132, routes/user_routes.py:185-211, routes/report_routes.py:12-155
Description: Os handlers do Blueprint fazem validação, consultas `Task.query`/`User.query`/`Category.query`, cálculo de "overdue", estatísticas e formatação de resposta no mesmo bloco (ex.: `summary_report` com ~90 linhas, `create_task` com ~70 linhas). Não existe camada de controller; `services/` não é usado.
Impact: Regras impossíveis de testar sem HTTP, alteração de uma regra exige mexer em várias rotas, rotas acopladas ao ORM.
Recommendation: Criar `controllers/` por domínio (tasks, users, categories, reports) com a regra de negócio; rotas ficam só com extração de parâmetros e serialização (P-04).

### #8 [HIGH] Acoplamento forte sem injeção de dependência e sem composition root (AP-09)
File: services/notification_service.py:15-20, routes/task_routes.py:2-5, routes/user_routes.py:2-4, routes/report_routes.py:2-5, app.py:9-31
Description: `NotificationService.send_email` instancia `smtplib.SMTP(...)` dentro do método; as rotas importam `db` e os models diretamente; `app.py` cria o `Flask` em nível de módulo (sem `create_app`), executa `db.create_all()` no import e fixa a configuração.
Impact: Impossível trocar banco/SMTP em teste sem monkeypatch; importar `app` (ex.: `seed.py`) já cria tabelas e configura tudo como efeito colateral.
Recommendation: Introduzir `create_app(config)` como composition root, injetar config/transporte SMTP no serviço e fazer as rotas dependerem de controllers (P-04).

### #9 [HIGH] Exclusões deixam dados órfãos / sem cascata (AP-10)
File: routes/report_routes.py:211-223, models/task.py:20-21, routes/user_routes.py:140-145
Description: `DELETE /categories/<id>` remove a categoria mas as tasks continuam com o `category_id` apagado (SQLite não aplica a FK por padrão e o relacionamento `db.relationship('Category', backref='tasks')` não tem cascade). Em `delete_user`, a remoção das tasks é feita manualmente em loop fora do `try`, antes da remoção do usuário.
Impact: Tasks apontando para categorias inexistentes (`category_name` nulo, relatórios inconsistentes); regra de integridade espalhada nas rotas.
Recommendation: Centralizar a exclusão no controller/model dentro de uma única transação, desassociando (`category_id = NULL`) ou removendo dependentes com rollback em falha (P-14).

### #10 [MEDIUM] Queries N+1 e contagens repetidas (AP-13)
File: routes/task_routes.py:41-57, routes/user_routes.py:22, routes/report_routes.py:15-28, routes/report_routes.py:53-56, routes/report_routes.py:159-163, routes/task_routes.py:275-279
Description: `GET /tasks` faz `User.query.get` e `Category.query.get` para cada task; `GET /users` acessa `len(u.tasks)` (lazy load) por usuário; o relatório executa 12 `COUNT` separados e uma query `Task.query.filter_by(user_id=u.id)` por usuário; `GET /categories` faz um `count()` por categoria; `/tasks/stats` faz 5 `COUNT` separados.
Impact: Número de queries cresce linearmente com os dados (1 + 2N em `/tasks`); latência alta em bases maiores.
Recommendation: Usar `joinedload`/`selectinload` para user/category e agregações `GROUP BY` (`func.count`) para estatísticas (P-08).

### #11 [MEDIUM] Validação de entrada ausente, incompleta ou que gera 500 (AP-14)
File: routes/task_routes.py:113, routes/task_routes.py:167-169, routes/task_routes.py:182, routes/task_routes.py:261, routes/task_routes.py:264, routes/report_routes.py:196-197, routes/report_routes.py:180, routes/user_routes.py:102-103, utils/helpers.py:19, utils/helpers.py:52, utils/helpers.py:57
Description: `priority < 1` com string causa `TypeError` (500) em create/update; `len(data['title'])` com `null` causa 500; `int(priority)`/`int(user_id)` em `/tasks/search` geram `ValueError` (500) com valores não numéricos; `update_category` faz `'name' in data` sem checar `data is None` (500 com body vazio); `color` não é validada e `name` de usuário pode virar vazio no update. Os helpers `validate_email`, `is_valid_color` e `process_task_data` existem mas não são usados.
Impact: Erros de cliente viram 500; regras de validação divergentes entre create e update.
Recommendation: Centralizar validação em `utils/validators.py` reutilizado por create/update, retornando 400 com as mensagens já existentes (P-10).

### #12 [MEDIUM] Error handling inconsistente — bare except e sem handler central (AP-15)
File: routes/task_routes.py:13, routes/task_routes.py:62-63, routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:221-223, routes/task_routes.py:236, routes/user_routes.py:87-90, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: Uso repetido de `except:` (bare), inclusive envolvendo todo o `GET /tasks`; cada handler faz seu próprio `rollback` + `jsonify({'error': ...}), 500`; não há `@app.errorhandler` nem exceções de domínio.
Impact: Engole `KeyboardInterrupt`/`SystemExit` e bugs reais, dificulta diagnóstico e gera respostas de erro inconsistentes.
Recommendation: Criar `middlewares/error_handler.py` com exceções de domínio (`ValidationError`, `NotFoundError`, `ConflictError`) mapeadas para `{'error': ...}` e 500 genérico com log (P-07).

### #13 [MEDIUM] Uso de APIs deprecated (AP-16)
File: models/task.py:52, routes/task_routes.py:31, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:141, routes/task_routes.py:210, routes/task_routes.py:215, routes/user_routes.py:29, routes/report_routes.py:105, services/notification_service.py:35, utils/helpers.py:38, utils/helpers.py:103
Description: `datetime.utcnow()` (deprecated desde Python 3.12) em models, rotas, services, helpers e seed; `Model.query.get(id)` (API legada no SQLAlchemy 2.x) em todas as rotas de detalhe/update/delete; `type(tags) == list`. Lista completa na tabela "Deprecated APIs" abaixo.
Impact: `DeprecationWarning` em runtime e quebra em versões futuras de Python/SQLAlchemy.
Recommendation: Usar `datetime.now(timezone.utc)` (normalizado para naive UTC para manter o formato serializado), `db.session.get(Model, id)` e `isinstance(x, list)` (P-11).

### #14 [MEDIUM] Duplicação de regras e serialização (AP-18)
File: routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:162-180, routes/report_routes.py:33-36, routes/report_routes.py:132-135, routes/task_routes.py:110, routes/task_routes.py:177, routes/user_routes.py:61, routes/user_routes.py:106, models/task.py:39, utils/helpers.py:75
Description: O cálculo de "overdue" (`due_date < utcnow()` e status não final) está copiado em 6 lugares, embora `Task.is_overdue()` exista em models/task.py:50-60; `GET /tasks` reescreve à mão o `Task.to_dict()`; a lista de status válidos aparece em 4 lugares e a regex de e-mail em 2.
Impact: Mudar a regra exige editar N lugares; risco alto de divergência.
Recommendation: Usar `Task.is_overdue()`/`to_dict()` como fonte única e constantes/validators compartilhados (P-12).

### #15 [MEDIUM] Estado mutável em memória no serviço de notificação (AP-08)
File: services/notification_service.py:6, services/notification_service.py:31-36, services/notification_service.py:43-48
Description: `self.notifications = []` funciona como "banco" de notificações em memória da instância. Severidade reduzida de HIGH para MEDIUM porque o serviço não é importado por nenhuma rota (não alcançável pela API hoje).
Impact: Dados perdidos a cada restart e inconsistentes entre processos/workers quando o serviço for usado.
Recommendation: Tornar o serviço sem estado, injetado pela composition root, com transporte SMTP configurável (P-16).

### #16 [LOW] Magic numbers e strings (AP-19)
File: routes/task_routes.py:96, routes/task_routes.py:99, routes/task_routes.py:113, routes/task_routes.py:182, routes/user_routes.py:64, routes/user_routes.py:115, routes/report_routes.py:129, routes/report_routes.py:180, app.py:34
Description: Limites de título `3`/`200`, prioridade `1..5`, senha mínima `4`, `priority <= 2` como "alta prioridade", cor `'#000000'` e porta `5000` literais, enquanto `utils/helpers.py:110-116` já define `MIN_TITLE_LENGTH`, `MAX_TITLE_LENGTH`, `MIN_PASSWORD_LENGTH`, `DEFAULT_COLOR` sem uso.
Impact: Regras de negócio escondidas e fáceis de divergir.
Recommendation: Usar constantes nomeadas em `utils/constants.py` e porta via config (P-12).

### #17 [LOW] Nomenclatura ruim / nomes enganosos (AP-20)
File: routes/report_routes.py:157-223, routes/report_routes.py:24-28, routes/report_routes.py:55, routes/task_routes.py:16, utils/helpers.py:110-116
Description: O CRUD de `/categories` está no Blueprint `report_bp` em `report_routes.py`; variáveis `p1`..`p5`, `u`, `t`, `c`, `cat`; constantes de domínio guardadas em `helpers.py`.
Impact: Dificulta localizar código e entender a intenção.
Recommendation: Mover categorias para `routes/category_routes.py` + `controllers/category_controller.py` e usar nomes descritivos internamente (P-15).

### #18 [LOW] print como mecanismo de log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39, utils/helpers.py:41
Description: Eventos e erros registrados com `print(...)` (ex.: `print(f"ERRO: {str(e)}")`). Os prints de `seed.py` são de script CLI e não entram.
Impact: Sem nível, sem timestamp padronizado, sem destino configurável.
Recommendation: Usar `logging` (`logger = logging.getLogger(__name__)`) (P-15).

### #19 [LOW] Imports não usados e código morto (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, utils/helpers.py:3-7, utils/helpers.py:9-55, models/task.py:38-48, models/user.py:34-38, services/notification_service.py:4-48
Description: `import os, sys, json, datetime` (só `datetime` é usado) em app.py; `json, os, sys, time` em task_routes; `hashlib, json` em user_routes; `format_date, calculate_percentage, json` em report_routes; `json` em models/task.py; `os, json, sys, math, hashlib` em helpers. Funções nunca chamadas: `validate_email`, `sanitize_string`, `generate_id`, `log_action`, `is_valid_color`, `process_task_data`, `Task.validate_status`, `Task.validate_priority`, `User.is_admin`; `NotificationService` não é importado em lugar nenhum.
Impact: Ruído, falsa impressão de que validações existem e são aplicadas.
Recommendation: Remover imports mortos; reaproveitar ou apagar helpers não usados (P-15).

================================
Total: 19 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/task.py:52 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| routes/task_routes.py:31, 72, 215, 285 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| routes/user_routes.py:172 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| routes/report_routes.py:35, 42, 45, 71, 133 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| services/notification_service.py:35 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| utils/helpers.py:38 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| seed.py:66, 67, 69, 70, 74 | `datetime.utcnow()` | `datetime.now(timezone.utc)` |
| models/*.py (default=`datetime.utcnow`) — models/task.py:15-16, models/user.py:14, models/category.py:11 | `datetime.utcnow` como default | função `utcnow()` própria baseada em `datetime.now(timezone.utc)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227 | `Model.query.get(id)` | `db.session.get(Model, id)` |
| routes/user_routes.py:29, 94, 136, 155 | `Model.query.get(id)` | `db.session.get(Model, id)` |
| routes/report_routes.py:105, 192, 213 | `Model.query.get(id)` | `db.session.get(Model, id)` |
| routes/task_routes.py:141, 210; utils/helpers.py:103 | `type(x) == list` | `isinstance(x, list)` |

## Proposed MVC structure (preview da Fase 3)
Classificação: **parcialmente em camadas** → preserva `models/`, `routes/`, `services/`, `utils/` e cria as camadas que faltam.
```
task-manager-api/
├── app.py                      # entry point fino: create_app() + run (HOST/PORT/DEBUG da config)
├── seed.py                     # usa create_app() + models (hash forte)
├── .env.example
├── config/settings.py          # Settings: lê os.environ
├── database.py                 # extensão SQLAlchemy
├── models/                     # task.py, user.py, category.py (to_dict seguro, is_overdue, hash forte)
├── controllers/                # task_, user_, category_, report_controller.py (regras + queries)
├── routes/                     # task_, user_, category_, report_routes.py (só HTTP)
├── services/                   # notification_service.py (sem estado, SMTP injetado), token_service.py
├── middlewares/                # error_handler.py, auth.py (require_admin)
└── utils/                      # validators.py, constants.py, time.py
```

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
