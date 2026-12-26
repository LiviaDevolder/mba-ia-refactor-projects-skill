# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-24

## Summary
CRITICAL: 5 | HIGH: 2 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] Escrita, exclusão e relatórios administrativos sem autenticação (AP-04)
File: routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:225-238, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/report_routes.py:167-188, routes/report_routes.py:190-209, routes/report_routes.py:211-223
Description: Nenhuma rota verifica credencial. `POST /users` aceita `role` do body (user_routes.py:52, 78), `PUT /users/<id>` troca `password`, `role` e `active` de qualquer conta (user_routes.py:114-125), e qualquer cliente apaga usuários, tasks e categorias ou lê os relatórios.
Impact: Auto-promoção a admin, tomada de conta, destruição de dados e leitura de relatórios administrativos por anônimos.
Recommendation: Exigir token de usuário nas escritas de tasks e de usuários, limitadas ao próprio usuário ou admin; exigir a senha atual (`current_password`) na troca de senha por não admin; aceitar `role` e `active` só de admin, inclusive no cadastro; exigir admin (token de usuário admin ou `ADMIN_TOKEN`) em `GET /reports/summary`, `DELETE /users/<id>` e nas escritas de categorias; permitir `GET /reports/user/<id>` só ao próprio usuário ou admin (P-13).

### #2 [CRITICAL] Exposição de hash de senha e de dados pessoais (AP-06)
File: models/user.py:16-25, routes/user_routes.py:10-25, routes/user_routes.py:27-40, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:153-183, routes/user_routes.py:207-211, routes/task_routes.py:11-63, routes/task_routes.py:65-83, routes/task_routes.py:240-271, routes/task_routes.py:273-299, routes/report_routes.py:157-165
Description: `User.to_dict()` inclui `'password': self.password` e é devolvido em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`. Listagem de usuários (e-mail, papel), tasks de cada pessoa, busca, estatísticas (`/tasks/stats`) e o `task_count` de `/categories` saem sem credencial. Severidade elevada de HIGH para CRITICAL: exposto sem autenticação.
Impact: Qualquer anônimo obtém os hashes MD5, e-mails, papéis e tarefas de todos os usuários.
Recommendation: Remover `password` de toda serialização; exigir admin em `GET /users`; permitir `GET /users/<id>` e `GET /users/<id>/tasks` só ao próprio usuário ou admin; exigir token em `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search` e `GET /tasks/stats`, devolvendo a não admin só as próprias tasks e os próprios números; incluir `task_count` em `GET /categories` só para admin (P-06, P-13).

### #3 [CRITICAL] Senhas com MD5 sem salt (AP-05)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara o mesmo MD5.
Impact: Hashes revertidos por tabela pronta em segundos, ainda mais com o mínimo de 4 caracteres e os hashes expostos pela API.
Recommendation: Trocar por `generate_password_hash`/`check_password_hash` do Werkzeug; aceitar o hash MD5 de um banco existente no primeiro login bem-sucedido e regravá-lo no formato novo (P-05).

### #4 [CRITICAL] Token falso e autenticação inexistente (AP-11)
File: routes/user_routes.py:207-211
Description: O login devolve `'fake-jwt-token-' + str(user.id)`, previsível, sem assinatura nem expiração, e nenhuma rota o verifica. Severidade elevada de HIGH para CRITICAL: está no caminho de autenticação.
Impact: Não há como saber quem chama a API; o token de qualquer usuário é adivinhado pelo id.
Recommendation: Emitir no mesmo campo `token` um token assinado com expiração (itsdangerous); validar assinatura, expiração e usuário ativo em um middleware `require_user` usado pelas rotas protegidas (P-13).

### #5 [CRITICAL] Segredos e credenciais hardcoded (AP-01)
File: app.py:13, services/notification_service.py:9-10, seed.py:19, seed.py:26, seed.py:33
Description: `SECRET_KEY = 'super-secret-key-123'`; `email_password = 'senha123'` da conta SMTP; o seed cria um admin com senha `'1234'`.
Impact: Quem lê o repositório conhece os segredos e poderá forjar tokens assinados com a chave publicada.
Recommendation: Ler `SECRET_KEY` e as credenciais SMTP do ambiente, sem valor literal no código; documentar as variáveis em `.env.example` com os segredos vazios; criar as contas de exemplo apenas com `SEED_DATABASE=true` (P-01).

### #6 [HIGH] Debug ligado, bind em todas as interfaces e CORS aberto (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` e `CORS(app)` sem origens.
Impact: O debugger do Werkzeug fica exposto na rede (execução de código) e qualquer site chama a API pelo navegador.
Recommendation: Ler `DEBUG` (padrão `false`), `HOST` (padrão `127.0.0.1`), `PORT` (padrão 5000) e `CORS_ORIGINS` (vazio não libera nenhuma origem) da configuração (P-01).

### #7 [HIGH] Regra de negócio e acesso a dados nas rotas (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:273-299, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/user_routes.py:42-90, routes/user_routes.py:92-132
Description: Os handlers validam, consultam o ORM, calculam atraso e produtividade e formatam a resposta; não há camada de controller e os blueprints importam `db` e os models direto (acoplamento, AP-09). Ficam também em `report_routes.py` as rotas de categorias.
Impact: Regras não testáveis sem HTTP e cópias que divergem (create e update validam de formas diferentes).
Recommendation: Criar `controllers/` por domínio com toda a regra e o acesso a dados; deixar nas rotas só HTTP (extrair, chamar o controller, responder); injetar a sessão do banco nos controllers a partir de um `create_app()`; separar as rotas e o controller de categorias (P-04, P-16).

### #8 [MEDIUM] Validação ausente ou incompleta (AP-14)
File: routes/task_routes.py:96-100, routes/task_routes.py:113, routes/task_routes.py:134-144, routes/task_routes.py:166-213, routes/task_routes.py:260-264, routes/user_routes.py:61-65, routes/user_routes.py:102-125, routes/report_routes.py:167-202
Description: `priority < 1` com texto e `len(title)` com número geram `TypeError`; `int(priority)` na busca gera `ValueError`; `active` aceita qualquer tipo; `user_id: 0` passa sem checagem e é gravado; categorias não validam tipo nem cor e `'name' in data` com corpo `null` quebra.
Impact: Respostas 500 com entrada do cliente e dados incoerentes, inclusive referência a usuário inexistente.
Recommendation: Centralizar validadores de tipo, limites e existência usados por create e update; responder 400/404 no formato atual; limitar o tamanho do corpo (P-10).

### #9 [MEDIUM] Queries N+1 (AP-13)
File: routes/task_routes.py:41-57, routes/task_routes.py:275-279, routes/report_routes.py:19-28, routes/report_routes.py:53-56, routes/report_routes.py:161-164, routes/user_routes.py:22
Description: `User.query.get` e `Category.query.get` por task, uma consulta de tasks por usuário e por categoria, `len(u.tasks)` por usuário e várias contagens separadas.
Impact: O número de consultas cresce com o volume de dados.
Recommendation: Usar `joinedload`/`selectinload` e contagens com `GROUP BY` (P-08).

### #10 [MEDIUM] Error handling inconsistente (AP-15)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:151-154, routes/task_routes.py:204, routes/task_routes.py:236, routes/user_routes.py:87-90, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46-50, utils/helpers.py:88
Description: `except:` sem tipo repetido, falhas engolidas sem log (`get_tasks`) e nenhum `errorhandler` central; 404/405 do framework saem em HTML.
Impact: Erros difíceis de diagnosticar e respostas em formatos diferentes.
Recommendation: Criar exceções de domínio e um error handler central no formato `{"error": ...}`, com detalhe só no log; remover os `except:` (P-07).

### #11 [MEDIUM] Regras duplicadas (AP-18)
File: routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:283-287, routes/user_routes.py:162-180, routes/report_routes.py:33-36, routes/report_routes.py:132-135, routes/task_routes.py:110, routes/task_routes.py:177, routes/user_routes.py:61, routes/user_routes.py:106
Description: O cálculo de atraso é reescrito 6 vezes apesar de existir `Task.is_overdue()` (models/task.py:50-60); serialização de task, listas de status e regex de e-mail também se repetem.
Impact: Uma mudança de regra precisa ser feita em vários lugares.
Recommendation: Usar `Task.is_overdue()` e `to_dict()` em todas as rotas e concentrar constantes e validadores (P-12).

### #12 [MEDIUM] APIs deprecated ou legadas (AP-16)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:141, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:210, routes/task_routes.py:215, routes/task_routes.py:227, routes/task_routes.py:285, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:105, routes/report_routes.py:133, routes/report_routes.py:192, routes/report_routes.py:213, services/notification_service.py:35, utils/helpers.py:38, utils/helpers.py:103
Description: `datetime.utcnow` (deprecated desde Python 3.12; ambiente com 3.13), `Query.get` (legado no SQLAlchemy 2.x) e `type(x) == list` (idioma antigo, não deprecated).
Impact: Avisos de depreciação e quebra em versões futuras.
Recommendation: Usar `datetime.now(timezone.utc)` sem tzinfo, `db.session.get()` e `isinstance` (P-11).

### #13 [LOW] Magic numbers e strings soltos (AP-19)
File: routes/task_routes.py:96-99, routes/task_routes.py:113, routes/user_routes.py:64, routes/user_routes.py:71, routes/report_routes.py:45, routes/report_routes.py:129, routes/report_routes.py:180
Description: Limites `3`, `200`, `1..5`, senha mínima `4`, janela de `7` dias, prioridade alta `<= 2` e cor `'#000000'` soltos, embora `utils/helpers.py:110-116` já defina constantes.
Impact: Regras implícitas e fáceis de alterar pela metade.
Recommendation: Usar constantes nomeadas em um único módulo (P-12).

### #14 [LOW] Código morto e imports não usados (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-48, utils/helpers.py:1-116, services/notification_service.py:4-48, requirements.txt:4-6
Description: Imports sem uso; helpers e validadores que nenhuma rota chama; `NotificationService` nunca instanciado (guarda notificações em lista na memória); `marshmallow`, `requests` e `python-dotenv` declarados sem uso.
Impact: Ruído e falsa impressão de funcionalidades.
Recommendation: Remover o que não for usado pela nova estrutura (P-15).

### #15 [LOW] print como log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: Eventos e erros da aplicação vão para `print`; o de criação de usuário inclui o nome da pessoa.
Impact: Sem nível, origem ou controle de saída.
Recommendation: Usar `logging` sem dados pessoais (P-15).

### #16 [LOW] Nomes curtos (AP-20)
File: routes/task_routes.py:16, routes/user_routes.py:14, routes/user_routes.py:161, routes/report_routes.py:24-28, routes/report_routes.py:55
Description: `t`, `u`, `p1`..`p5` em blocos longos.
Impact: Leitura mais lenta.
Recommendation: Nomes descritivos (P-15).

================================
Total: 16 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31,215,285, routes/user_routes.py:172, routes/report_routes.py:35,42,45,71,133, services/notification_service.py:35, utils/helpers.py:38 | `datetime.utcnow` (deprecated no Python 3.12+) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42,51,67,117,122,158,188,195,227, routes/user_routes.py:29,94,136,155, routes/report_routes.py:105,192,213 | `Model.query.get(id)` (legado no SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| routes/task_routes.py:141,210, utils/helpers.py:103 | `type(x) == list` (idioma antigo, não deprecated) | `isinstance(x, list)` |

## Proposed MVC structure (preview da Fase 3)
```
task-manager-api/
├── app.py                    # entry point fino
├── .env.example
├── seed.py
├── database.py
├── config/settings.py
├── models/                   # task, user, category (mantidos)
├── controllers/              # task, user, auth, report, category
├── routes/                   # task, user, report, category (só HTTP)
├── middlewares/              # auth, error_handler
├── services/                 # só o que for usado
└── utils/                    # constants, validators, errors
```

Phase 2 complete. Report saved to ../reports/audit-task-manager-api.md
Proceed with refactoring (Phase 3)? [y/n]
