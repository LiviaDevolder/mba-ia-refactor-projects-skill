# Architecture Audit Report — task-manager-api

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python 3.x + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-26

## Summary
CRITICAL: 5 | HIGH: 4 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] Endpoints destrutivos e de dados pessoais sem autenticação (AP-04)
File: routes/user_routes.py:10-25, routes/user_routes.py:27-40, routes/user_routes.py:42-90, routes/user_routes.py:92-132, routes/user_routes.py:134-151, routes/user_routes.py:153-183, routes/task_routes.py:11-299, routes/report_routes.py:12-155, routes/report_routes.py:157-223
Description: Nenhuma rota verifica credencial. `PUT /users/<id>` altera `password`, `role` e `active` de qualquer usuário (user_routes.py:114-125); `POST /users` aceita `role: admin` do corpo (user_routes.py:52, 78); `DELETE /users/<id>` apaga o usuário e todas as tasks dele; e-mails, tasks, relatórios e a gestão de categorias são públicos.
Impact: Qualquer cliente toma contas, vira administrador, apaga dados e lê dados pessoais e números de produtividade.
Recommendation: Exigir token de usuário nas leituras e escritas de tasks, devolvendo e permitindo a quem não é admin só as próprias (listagem, detalhe, busca e estatísticas); restringir GET /users, GET /reports/summary e escritas de categorias a admin; restringir GET, PUT e DELETE de /users/<id>, GET /users/<id>/tasks e GET /reports/user/<id> ao próprio usuário ou admin; aceitar role diferente de user no cadastro e mudanças de role/active só de admin; exigir current_password na troca de senha por quem não é admin; remover task_count de GET /categories para quem não é admin (P-13)

### #2 [CRITICAL] Autenticação falsa com token previsível (AP-11)
File: routes/user_routes.py:185-211
Description: O login devolve `'token': 'fake-jwt-token-' + str(user.id)` (linha 210), sem assinatura nem expiração, e nenhuma rota o verifica. Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação.
Impact: Basta conhecer o id para forjar o token de qualquer usuário.
Recommendation: Emitir no mesmo campo `token` um token assinado com expiração (itsdangerous); validar assinatura, expiração e usuário ativo num middleware require_user; aceitar em operações administrativas ADMIN_TOKEN ou token de usuário admin (P-13)

### #3 [CRITICAL] Senhas com MD5 sem salt (AP-05)
File: models/user.py:27-32
Description: `set_password` grava `hashlib.md5(pwd.encode()).hexdigest()` e `check_password` compara o mesmo MD5.
Impact: Hashes revertidos em segundos por tabelas prontas; senhas iguais geram hashes iguais.
Recommendation: Usar generate_password_hash e check_password_hash do Werkzeug; converter o hash MD5 de bancos existentes no primeiro login bem-sucedido; manter o seed gerando hash das mesmas senhas de exemplo (P-05)

### #4 [CRITICAL] Hash de senha exposto nas respostas (AP-06)
File: models/user.py:16-25, routes/user_routes.py:33, routes/user_routes.py:85-86, routes/user_routes.py:129, routes/user_routes.py:209
Description: `User.to_dict()` inclui `'password': self.password` (linha 21), devolvido por detalhe, cadastro, atualização e login. Severidade elevada de HIGH para CRITICAL porque a exposição ocorre sem autenticação.
Impact: `GET /users/1` entrega o MD5 da senha do administrador a qualquer cliente.
Recommendation: Remover o campo password de User.to_dict e de todas as respostas (P-06)

### #5 [CRITICAL] Segredos hardcoded (AP-01)
File: app.py:13, services/notification_service.py:7-10
Description: `SECRET_KEY = 'super-secret-key-123'` e, no serviço de e-mail, `email_user = 'taskmanager@gmail.com'` com `email_password = 'senha123'`. O serviço não é importado por nenhum módulo.
Impact: Quem lê o repositório conhece a chave de assinatura e a senha SMTP; a senha continua no histórico do git e deve ser trocada no provedor.
Recommendation: Ler SECRET_KEY do ambiente em src/config, gerando um valor aleatório quando ausente; remover services/notification_service.py com a credencial SMTP, por ser código não usado; documentar as variáveis em .env.example sem segredo utilizável (P-01)

### #6 [HIGH] Debug ligado, bind em todas as interfaces e CORS aberto (AP-12)
File: app.py:15, app.py:34
Description: `app.run(debug=True, host='0.0.0.0', port=5000)` e `CORS(app)` sem origens.
Impact: Debugger do Werkzeug exposto na rede permite execução de código; qualquer origem chama a API.
Recommendation: Ler DEBUG (padrão false), HOST (padrão 127.0.0.1) e PORT (padrão 5000) da configuração; restringir CORS a CORS_ORIGINS, vazio por padrão (P-01)

### #7 [HIGH] Integridade referencial não imposta (AP-10)
File: models/task.py:13-14, routes/task_routes.py:116-124, routes/task_routes.py:186-198, routes/user_routes.py:140-146, routes/report_routes.py:211-219
Description: As FKs são declaradas, mas o SQLite não as impõe (nenhum `PRAGMA foreign_keys`). `if user_id:` e `if data['user_id']:` pulam a checagem para o valor 0, que é gravado. A existência é checada em passo separado da gravação.
Impact: Tasks apontando para usuário ou categoria inexistente, por valor 0 ou por DELETE concorrente.
Recommendation: Ligar PRAGMA foreign_keys em toda conexão; rejeitar user_id e category_id inexistentes, inclusive 0; apagar as tasks na mesma transação do usuário; anular category_id na mesma transação da categoria; responder 409 em violação de integridade concorrente (P-14)

### #8 [HIGH] Regra de negócio e acesso a dados nas rotas (AP-07)
File: routes/task_routes.py:11-63, routes/task_routes.py:85-154, routes/task_routes.py:156-223, routes/task_routes.py:240-299, routes/user_routes.py:42-132, routes/report_routes.py:12-155, routes/report_routes.py:157-223
Description: Handlers validam, consultam o ORM, calculam atraso e produtividade e formatam a resposta; `summary_report` tem cerca de 90 linhas. Categorias estão dentro do Blueprint de relatórios.
Impact: Regras impossíveis de testar sem HTTP e repetidas entre rotas.
Recommendation: Mover regras e acesso a dados para controllers por domínio (task, user, auth, category, report); deixar as rotas só com HTTP; separar as rotas de categorias em category_routes (P-04)

### #9 [HIGH] Acoplamento forte e app global sem injeção de dependência (AP-09)
File: app.py:9-31, routes/task_routes.py:2-5, routes/user_routes.py:2-4, routes/report_routes.py:2-5
Description: `app` é criado no nível do módulo e `db.create_all()` roda no import; as rotas importam `db` e os models diretamente.
Impact: Não há como criar o app com outra configuração ou banco em teste; importar o módulo (como faz o seed) já altera o banco.
Recommendation: Criar a composition root create_app(config) em src/app.py; injetar sessão e settings nos controllers; manter as rotas dependentes só dos controllers (P-04)

### #10 [MEDIUM] Validação ausente, incompleta e duplicada (AP-14)
File: routes/task_routes.py:92-114, routes/task_routes.py:166-213, routes/task_routes.py:260-264, routes/user_routes.py:61-65, routes/user_routes.py:102-125, routes/report_routes.py:173-202, utils/helpers.py:57-108
Description: `priority < 1` com texto gera TypeError; `int(priority)` na busca gera ValueError; `update_category` usa `'name' in data` sem checar corpo; `name` e `active` são gravados sem validar; `process_task_data` existe e não é usado.
Impact: Respostas 500 para entrada inválida e dados incoerentes no banco.
Recommendation: Centralizar validadores de tipo, faixa e tamanho em utils e usá-los em create e update (P-10)

### #11 [MEDIUM] Tratamento de erros inconsistente (AP-15)
File: routes/task_routes.py:62-63, routes/task_routes.py:137-138, routes/task_routes.py:204-205, routes/task_routes.py:236-238, routes/user_routes.py:130-132, routes/user_routes.py:149-151, routes/report_routes.py:186-188, routes/report_routes.py:207-209, routes/report_routes.py:221-223, utils/helpers.py:46-50, utils/helpers.py:88-89
Description: `except:` sem tipo engole erros sem registrar; não há error handler central, então 404/405 do framework saem em HTML.
Impact: Falhas sem diagnóstico e formatos de erro diferentes.
Recommendation: Criar exceções de domínio e um error handler central no formato {"error": ...}, registrando o detalhe só no log (P-07)

### #12 [MEDIUM] Queries N+1 e contagens separadas (AP-13)
File: routes/task_routes.py:41-57, routes/task_routes.py:275-283, routes/user_routes.py:22, routes/report_routes.py:19-28, routes/report_routes.py:53-68, routes/report_routes.py:161-163
Description: `User.query.get` e `Category.query.get` por task; `len(u.tasks)` por usuário; uma consulta de tasks por usuário e uma contagem por categoria.
Impact: Número de consultas cresce com o volume de dados.
Recommendation: Usar joinedload para usuário e categoria e GROUP BY para as contagens (P-08)

### #13 [MEDIUM] APIs deprecated e legadas (AP-16)
File: models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:42, routes/task_routes.py:67, routes/task_routes.py:215, routes/user_routes.py:29, routes/report_routes.py:45, routes/report_routes.py:105
Description: `datetime.utcnow` é deprecated no Python 3.12+ (ambiente local: 3.13); `Model.query.get` é legado no SQLAlchemy 2.x. Demais ocorrências na tabela abaixo do relatório.
Impact: Warnings hoje e quebra em versões futuras.
Recommendation: Trocar por um utcnow baseado em datetime.now(timezone.utc) e por db.session.get (P-11)

### #14 [MEDIUM] Lógica duplicada (AP-18)
File: models/task.py:50-60, routes/task_routes.py:17-39, routes/task_routes.py:71-80, routes/task_routes.py:110, routes/task_routes.py:177, routes/task_routes.py:283-287, routes/user_routes.py:61, routes/user_routes.py:106, routes/user_routes.py:162-180, routes/report_routes.py:33-36, routes/report_routes.py:132-135, utils/helpers.py:19-23, utils/helpers.py:110-111
Description: A regra de atraso está copiada em cinco lugares apesar de existir `Task.is_overdue()`; serialização de task, listas de status e regex de e-mail são repetidas.
Impact: Mudança de regra exige vários pontos e tende a divergir.
Recommendation: Usar Task.is_overdue e Task.to_dict em todos os pontos e constantes únicas para status, roles e e-mail (P-12)

### #15 [LOW] Magic numbers e strings soltas (AP-19)
File: routes/task_routes.py:96-113, routes/user_routes.py:64, routes/user_routes.py:71, routes/report_routes.py:24-28, routes/report_routes.py:45, routes/report_routes.py:129
Description: Literais `3`, `200`, `1`, `5`, `4`, `7` e prioridade `<= 2` no meio da lógica, apesar de haver constantes em utils/helpers.py:110-116.
Impact: Intenção obscura e limites divergentes.
Recommendation: Mover limites para constantes nomeadas e usá-las (P-12)

### #16 [LOW] print como mecanismo de log (AP-21)
File: routes/task_routes.py:149, routes/task_routes.py:153, routes/task_routes.py:219, routes/task_routes.py:234, routes/user_routes.py:83, routes/user_routes.py:89, routes/user_routes.py:147, utils/helpers.py:39-41
Description: Eventos e erros registrados com `print`.
Impact: Sem nível, formato ou filtro.
Recommendation: Usar o módulo logging (P-15)

### #17 [LOW] Imports, código e dependências sem uso (AP-22)
File: app.py:7, models/task.py:3, models/task.py:38-48, models/user.py:34-38, routes/task_routes.py:7, routes/user_routes.py:6, routes/report_routes.py:7-8, utils/helpers.py:3-7, utils/helpers.py:9-57, requirements.txt:4-6
Description: Imports como `os, sys, json, time, hashlib` sem uso; `validate_status`, `validate_priority`, `is_admin` e os helpers nunca são chamados; `marshmallow`, `requests` e `python-dotenv` não são importados.
Impact: Ruído e superfície de dependências desnecessária.
Recommendation: Remover imports, funções e dependências sem uso (P-15)

### #18 [LOW] Nomes curtos e pouco descritivos (AP-20)
File: routes/task_routes.py:16, routes/user_routes.py:14, routes/report_routes.py:24-28, routes/report_routes.py:55, routes/report_routes.py:161
Description: `t`, `u`, `c` e `p1` a `p5` em laços e agregações longas.
Impact: Leitura mais difícil.
Recommendation: Renomear variáveis internas sem mudar o contrato (P-15)

================================
Total: 18 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| models/task.py:15-16, models/task.py:52, models/user.py:14, models/category.py:11, routes/task_routes.py:31, routes/task_routes.py:72, routes/task_routes.py:215, routes/task_routes.py:285, routes/user_routes.py:172, routes/report_routes.py:35, routes/report_routes.py:42, routes/report_routes.py:45, routes/report_routes.py:71, routes/report_routes.py:133, services/notification_service.py:35, utils/helpers.py:38, seed.py:66-67, seed.py:69-70, seed.py:74 | `datetime.utcnow` (deprecated desde Python 3.12) | `datetime.now(timezone.utc)` |
| routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `Model.query.get` (legado no SQLAlchemy 2.x) | `db.session.get(Model, id)` |
| routes/task_routes.py:141, routes/task_routes.py:210, utils/helpers.py:103 | `type(x) == list` (idioma antigo, não deprecated) | `isinstance(x, list)` |

## Proposed MVC structure (preview da Fase 3)
```
task-manager-api/
├── app.py              # entry point fino
├── seed.py
├── .env.example
└── src/
    ├── app.py          # create_app()
    ├── config/settings.py
    ├── database.py
    ├── models/         # task, user, category
    ├── controllers/    # task, user, auth, category, report
    ├── routes/         # task, user, auth, category, report, health
    ├── middlewares/    # auth, error_handler
    └── utils/          # validators, constants, clock
```

Phase 2 complete. Report saved to ../reports/audit-project-3.md.
Proceed with refactoring (Phase 3)? [y/n]
