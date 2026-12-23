# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Escritas destrutivas e de privilégio sem autenticação (AP-04)
File: routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:225-238, routes/report_routes.py:167-188, routes/report_routes.py:190-209, routes/report_routes.py:211-223
Description: Nenhuma rota de escrita verifica quem chama. `PUT /users/<id>` aceita `password`, `role` e `active` de qualquer usuário; `POST /users` aceita `role: "admin"` do body (linha 52); `DELETE /users/<id>` apaga a conta e todas as tasks dela; tasks e categorias podem ser criadas, alteradas e apagadas por anônimos.
Impact: Qualquer cliente anônimo vira admin, troca a senha de terceiros e toma a conta, ou apaga todos os dados da aplicação.
Recommendation: Exigir token de usuário em `PUT /users/<id>` e `DELETE /users/<id>`, permitidos só ao próprio usuário e a admin; aceitar `role` e `active` só de admin; recusar com 403 o cadastro com `role` diferente de `user` feito por não admin; exigir `current_password` na troca de senha por não admin; exigir token de usuário em `POST /tasks`, `PUT /tasks/<id>` e `DELETE /tasks/<id>`, permitidos só ao dono da task e a admin; exigir admin em `POST /categories`, `PUT /categories/<id>` e `DELETE /categories/<id>` (P-13)

### #2 [CRITICAL] Token de autenticação falso e previsível (AP-11)
File: routes/user_routes.py:210
Description: O login devolve `'fake-jwt-token-' + str(user.id)`, sem assinatura nem expiração, e nenhuma rota o verifica. Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação.
Impact: O token de qualquer usuário é adivinhado pelo id, então a API não tem como identificar quem a chama.
Recommendation: Emitir no mesmo campo `token` um token assinado com `SECRET_KEY` e com expiração; validar assinatura, expiração e usuário ativo num middleware usado por todas as rotas protegidas (P-13)

### #3 [CRITICAL] Senhas armazenadas com MD5 sem salt (AP-05)
File: models/user.py:29, models/user.py:32
Description: `set_password` e `check_password` usam `hashlib.md5(pwd.encode()).hexdigest()`, sem salt, e a comparação é feita com `==`.
Impact: Um vazamento do banco revela as senhas em segundos com rainbow tables; senhas iguais geram hashes iguais.
Recommendation: Gravar senhas com `generate_password_hash` do Werkzeug; verificar com `check_password_hash`; fazer o seed gravar o novo hash das mesmas senhas de exemplo (P-05)

### #4 [CRITICAL] Hash da senha exposto nas respostas da API (AP-06)
File: models/user.py:21, routes/user_routes.py:33, routes/user_routes.py:85, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password` e é devolvido por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`. Severidade elevada de HIGH para CRITICAL porque a leitura não exige autenticação.
Impact: Um anônimo percorre os ids, coleta os hashes MD5 de todos os usuários e recupera as senhas.
Recommendation: Remover o campo `password` de `User.to_dict()` e, com isso, de todas as respostas (P-06)

### #5 [CRITICAL] Credenciais hardcoded no código (AP-01)
File: app.py:13, services/notification_service.py:9-10
Description: `SECRET_KEY = 'super-secret-key-123'` em app.py e as credenciais SMTP `taskmanager@gmail.com` / `senha123` em `NotificationService.__init__`. Esses valores já foram publicados no repositório: se forem reais, a troca no provedor é uma ação manual da equipe.
Impact: Quem lê o repositório pode forjar qualquer dado assinado com a chave e usar a conta de e-mail.
Recommendation: Ler `SECRET_KEY` do ambiente em `config/settings.py`, com chave aleatória por processo quando ausente; remover as credenciais SMTP do código junto com o serviço sem uso (finding #14); criar `.env.example` com os segredos vazios e o comando para gerá-los (P-01)

### #6 [HIGH] Dados pessoais de usuários legíveis sem autenticação (AP-06)
File: routes/user_routes.py:10-25, routes/user_routes.py:27-40, routes/user_routes.py:153-183, routes/task_routes.py:11-63, routes/task_routes.py:65-83, routes/task_routes.py:240-271, routes/report_routes.py:53-68, routes/report_routes.py:103-155
Description: `GET /users`, `GET /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/summary` e `GET /reports/user/<id>` devolvem e-mail, papel, estado da conta ou a produtividade individual sem pedir credencial. `GET /tasks`, `GET /tasks/<id>` e `GET /tasks/search` (routes/task_routes.py) entregam as mesmas tasks com o responsável e o status, o que permite reconstruir a produtividade de cada pessoa.
Impact: Um anônimo obtém a lista de e-mails, descobre quais contas são admin e lê o relatório de desempenho de cada pessoa.
Recommendation: Exigir admin em `GET /users` e `GET /reports/summary`; exigir token do próprio usuário ou de admin em `GET /users/<id>`, `GET /users/<id>/tasks` e `GET /reports/user/<id>`; exigir token em `GET /tasks`, `GET /tasks/<id>` e `GET /tasks/search`, devolvendo a quem não é admin só as próprias tasks (P-13)
Nota (code review): as leituras de `/tasks` foram incluídas neste finding depois da Fase 3, porque contornavam a proteção de `/users/<id>/tasks` e `/reports/user/<id>`.

### #7 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` fixo no código e `CORS(app)` sem restrição de origem.
Impact: O debugger do Werkzeug fica acessível na rede (execução de código com o PIN, stack traces no navegador) e páginas de qualquer origem leem as respostas da API.
Recommendation: Ler `DEBUG`, `HOST` e `PORT` do ambiente com padrões `false`, `127.0.0.1` e `5000`; restringir o CORS às origens listadas em `CORS_ORIGINS`, sem nenhuma origem liberada por padrão (P-01)

### #8 [HIGH] Regra de negócio e acesso a dados nas rotas (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:240-271, routes/task_routes.py:273-299, routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/user_routes.py:153-183, routes/user_routes.py:185-211, routes/report_routes.py:12-101, routes/report_routes.py:103-155, routes/report_routes.py:157-223
Description: Os handlers validam, consultam o ORM, calculam atraso e taxa de conclusão, fazem commit e montam o JSON. `summary_report` tem 90 linhas, `create_task` 70 e `update_task` 68. O CRUD de categorias está dentro de `report_routes.py`.
Impact: Nenhuma regra pode ser testada ou reutilizada sem HTTP, e uma mudança de regra exige editar várias rotas.
Recommendation: Criar um controller por domínio (task, user, auth, category, report) com validação, regras e orquestração; mover as consultas ORM para os models; deixar as rotas só com HTTP, sem importar ORM nem models; mover as rotas de categorias para `routes/category_routes.py` (P-04)

### #9 [HIGH] Acoplamento forte sem composition root (AP-09)
File: app.py:9-31, routes/task_routes.py:2-5, routes/user_routes.py:2-4, routes/report_routes.py:2-5, seed.py:2
Description: `app` é criado e configurado no import, com banco `tasks.db` fixo (app.py:11) e `db.create_all()` executado como efeito colateral. As rotas importam `db` e os models diretamente, e o seed precisa importar o `app` global.
Impact: Não dá para subir a aplicação com outra configuração ou outro banco, nem trocar dependências em testes, sem monkeypatch.
Recommendation: Criar `create_app(settings)` em app.py como composition root; instanciar ali os controllers com a sessão e os serviços injetados no construtor; entregar os controllers aos blueprints por parâmetro; ler `DATABASE_URL` da configuração; fazer o seed usar `create_app()` (P-04)

### #10 [MEDIUM] Queries N+1 e contagens repetidas (AP-13)
File: routes/task_routes.py:41-57, routes/task_routes.py:275-287, routes/user_routes.py:14-22, routes/report_routes.py:15-43, routes/report_routes.py:55-68, routes/report_routes.py:161-164
Description: `GET /tasks` faz até 2 consultas por task (`User.query.get`, `Category.query.get`); `GET /users` carrega as tasks de cada usuário só para `len(u.tasks)`; `/categories` e `/reports/summary` consultam por item; o resumo usa 9 `COUNT` separados para status e prioridade e carrega todas as tasks para contar atrasos.
Impact: O número de consultas cresce com o volume de dados e degrada as listagens e os relatórios.
Recommendation: Usar `joinedload` para usuário e categoria; trocar as contagens por `GROUP BY`; filtrar as tasks atrasadas no banco (P-08)

### #11 [MEDIUM] Validação de entrada ausente ou incompleta (AP-14)
File: routes/task_routes.py:96-114, routes/task_routes.py:116-124, routes/task_routes.py:140-144, routes/task_routes.py:166-198, routes/task_routes.py:209-213, routes/task_routes.py:260-264, routes/user_routes.py:61-65, routes/user_routes.py:102-125, routes/user_routes.py:194-201, routes/report_routes.py:173-180, routes/report_routes.py:196-202
Description: Tipos não são checados: `priority: "alta"`, `title: 123` ou `/tasks/search?priority=abc` geram exceção; `update_category` faz `'name' in data` sem checar body nulo; `user_id: 0` passa pelo `if user_id:` e é gravado apontando para um usuário inexistente; `color` não é validada; o e-mail não é normalizado, permitindo contas que diferem só por maiúsculas.
Impact: Entrada inválida vira erro 500 ou dado incoerente gravado no banco.
Recommendation: Centralizar a validação de tipo, tamanho e formato em `utils/validators.py`, usada por create e update, respondendo 400 (P-10)

### #12 [MEDIUM] Error handling inconsistente (AP-15)
File: routes/task_routes.py:62, routes/task_routes.py:137, routes/task_routes.py:151, routes/task_routes.py:204, routes/task_routes.py:221, routes/task_routes.py:236, routes/user_routes.py:87, routes/user_routes.py:130, routes/user_routes.py:149, routes/report_routes.py:186, routes/report_routes.py:207, routes/report_routes.py:221, utils/helpers.py:46, utils/helpers.py:49, utils/helpers.py:88
Description: Doze blocos `except:` sem tipo e três `except Exception`, quase todos com resposta 500 montada à mão. Não existe `errorhandler` central, então 404 de rota, 405 e exceções não tratadas saem em HTML, enquanto o resto da API responde `{"error": ...}`.
Impact: As falhas somem sem registro em log e o cliente recebe dois formatos de erro.
Recommendation: Lançar exceções de domínio nos controllers e tratá-las num error handler central que responde `{"error": ...}`, preserva os 4xx do framework e registra os 500 no log (P-07)

### #13 [MEDIUM] Uso de APIs deprecated (AP-16)
File: models/user.py:14, models/category.py:11, models/task.py:15-16, models/task.py:52, routes/task_routes.py:31, routes/task_routes.py:42, routes/task_routes.py:51, routes/task_routes.py:67, routes/task_routes.py:72, routes/task_routes.py:117, routes/task_routes.py:122, routes/task_routes.py:158, routes/task_routes.py:188, routes/task_routes.py:195, routes/task_routes.py:215, routes/task_routes.py:227, routes/task_routes.py:285, routes/user_routes.py:29, routes/user_routes.py:94, routes/user_routes.py:136, routes/user_routes.py:155, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:105, routes/report_routes.py:133, routes/report_routes.py:192, routes/report_routes.py:213, seed.py:66-67, seed.py:69-70, seed.py:74, services/notification_service.py:35, utils/helpers.py:38
Description: `datetime.utcnow()` é deprecated a partir do Python 3.12 e `Query.get()` é API legada no SQLAlchemy 2.x. O restante do uso de `Model.query` também pertence à API legada.
Impact: Avisos de deprecação no log e quebra quando as APIs forem removidas.
Recommendation: Usar um helper `utcnow()` baseado em `datetime.now(timezone.utc)`; trocar `Model.query.get(id)` por `session.get(Model, id)` e as demais consultas por `db.select` (P-11)

### #14 [MEDIUM] NotificationService acoplado ao SMTP e sem uso (AP-09)
File: services/notification_service.py:4-48
Description: A classe abre `smtplib.SMTP(...)` dentro do método de negócio, sem timeout, monta o cabeçalho à mão com o título da task e guarda notificações numa lista em memória (`self.notifications`, AP-08). Nenhum arquivo a importa. Severidade reduzida de HIGH para MEDIUM porque o código não é alcançável pela API.
Impact: Código morto que carrega uma credencial; se fosse ligado como está, bloquearia requisições e perderia as notificações a cada restart.
Recommendation: Remover `services/notification_service.py`; ligar o envio de e-mail seria um comportamento novo e não faz parte desta refatoração (P-15)

### #15 [MEDIUM] Regras e serialização duplicadas (AP-18)
File: routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:96-114, routes/task_routes.py:167-184, routes/task_routes.py:284-287, routes/user_routes.py:15-23, routes/user_routes.py:61, routes/user_routes.py:106, routes/user_routes.py:162-180, routes/report_routes.py:34-36, routes/report_routes.py:132-135, models/task.py:38-60, utils/helpers.py:57-108
Description: O cálculo de atraso está copiado em 6 lugares das rotas, embora `Task.is_overdue()` exista. A serialização de task é refeita à mão em duas rotas, e as validações de task aparecem no create, no update, no model e em `process_task_data`, que ninguém chama.
Impact: Uma mudança de regra precisa ser repetida em vários pontos e tende a divergir.
Recommendation: Usar `Task.is_overdue()` e `to_dict()` como fonte única; manter um só validador para create e update (P-12)

### #16 [LOW] Magic numbers e strings (AP-19)
File: routes/task_routes.py:96-113, routes/task_routes.py:167-182, routes/user_routes.py:64, routes/user_routes.py:71, routes/user_routes.py:115, routes/user_routes.py:120, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129
Description: Limites de título (3 e 200), tamanho mínimo de senha (4), prioridades (1 a 5), a janela de 7 dias e as listas de status e papéis estão escritos na lógica, embora parte exista como constante sem uso em `utils/helpers.py:110-116`.
Impact: O significado dos valores não fica claro e a alteração exige busca manual.
Recommendation: Concentrar os valores em `utils/constants.py` e usá-los em toda a aplicação (P-12)

### #17 [LOW] Imports não usados e código morto (AP-22)
File: app.py:7, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, models/task.py:3, models/task.py:38-60, models/user.py:34-38, utils/helpers.py:3-7, utils/helpers.py:9-116, requirements.txt:4-6
Description: Imports sem uso (`os`, `sys`, `json`, `time`, `math`, `hashlib`); nenhum helper de `utils/helpers.py` é chamado; `is_admin`, `is_overdue`, `validate_status` e `validate_priority` também não. `marshmallow`, `requests` e `python-dotenv` estão no manifesto sem uso.
Impact: Ruído na leitura e dependências desnecessárias para manter.
Recommendation: Remover imports, helpers e dependências sem uso; reaproveitar `is_admin`, `is_overdue`, `calculate_percentage` e `python-dotenv` na nova estrutura (P-15)

### #18 [LOW] print usado como log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, services/notification_service.py:21, services/notification_service.py:24, utils/helpers.py:39-41
Description: Eventos e erros são escritos com `print`, sem nível nem origem. Os prints de `seed.py:93-96` são saída legítima de script.
Impact: Não dá para filtrar por severidade nem direcionar os logs.
Recommendation: Usar `logging.getLogger(__name__)` com níveis adequados (P-15)

### #19 [LOW] Nomes pouco descritivos (AP-20)
File: routes/report_routes.py:24-28, routes/report_routes.py:33, routes/report_routes.py:55, routes/report_routes.py:161, routes/task_routes.py:16, routes/user_routes.py:14, models/category.py:14, utils/helpers.py:83
Description: Variáveis como `p1` a `p5`, `t`, `u`, `c`, `d` e `p` em funções longas.
Impact: Leitura mais lenta, principalmente em `summary_report`.
Recommendation: Usar nomes descritivos (`task`, `user`, `category`, `priority_counts`) nas variáveis internas, sem mudar os campos da API (P-15)

================================
Total: 19 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/user.py:14, models/category.py:11, models/task.py:15-16, models/task.py:52 | `datetime.utcnow` (Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133 | `datetime.utcnow` (Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| seed.py:66, 67, 69, 70, 74; services/notification_service.py:35; utils/helpers.py:38 | `datetime.utcnow` (Python ≥ 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227 | `Query.get()` (legada no SQLAlchemy 2.x) | `session.get(Model, id)` |
| routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `Query.get()` (legada no SQLAlchemy 2.x) | `session.get(Model, id)` |

`type(x) == list` (routes/task_routes.py:141, 210 e utils/helpers.py:103) é só um idioma antigo, não uma API deprecated; será trocado por `isinstance`.

## Proposed MVC structure (preview da Fase 3)
```
task-manager-api/
├── app.py                     # composition root: create_app() + entry point
├── database.py                # extensão SQLAlchemy
├── seed.py                    # usa create_app()
├── requirements.txt
├── .env.example
├── config/settings.py         # configuração via ambiente
├── models/                    # task, user, category: entidades e consultas
├── controllers/               # task, user, auth, category, report
├── routes/                    # View: task, user, auth, category, report, system
├── middlewares/               # auth.py, error_handler.py
├── services/token_service.py  # tokens assinados com expiração
└── utils/                     # constants, errors, validators, helpers
```

Phase 2 complete. Report saved to ../reports/audit-project-3.md.
Proceed with refactoring (Phase 3)? [y/n]
