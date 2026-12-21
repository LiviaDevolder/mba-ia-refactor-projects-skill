# Architecture Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.x + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-20

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 4 | LOW: 4

## Findings

### #1 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: Praticamente todo acesso a dados monta SQL por concatenação com valores vindos do request, ex.: "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" (login), "INSERT INTO produtos ... VALUES ('" + nome + "', ..." e a busca "nome LIKE '%" + termo + "%'" com termo de `?q=`. Inclui o caminho de autenticação (login).
Impact: Login bypass com `' OR '1'='1' --`, leitura de qualquer tabela (UNION), alteração/destruição de dados; strings com um apóstrofo legítimo (ex.: "Copo d'água") quebram as queries com 500.
Recommendation: Usar queries parametrizadas com placeholders `?` e tupla de parâmetros em todo o acesso a dados (P-02).

### #2 [CRITICAL] Endpoints administrativos destrutivos sem autenticação (AP-04)
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` executa `DELETE FROM` em itens_pedido, pedidos, produtos e usuarios sem nenhum controle; `POST /admin/query` executa `cursor.execute(dados["sql"])` com SQL arbitrário do body (também AP-02) e faz `db.commit()` para comandos não-SELECT. Nenhum decorator/checagem de autenticação.
Impact: Qualquer cliente anônimo apaga o banco inteiro ou executa qualquer SQL (DROP, UPDATE de senhas, exfiltração).
Recommendation: Proteger com decorator `require_admin` (token via configuração), remover ou desabilitar por configuração o executor de SQL arbitrário e mover os handlers para controller/rota de admin (P-13).

### #3 [CRITICAL] Senhas armazenadas e comparadas em texto puro (AP-05)
File: models.py:109-111, models.py:126-129, database.py:75-83
Description: `criar_usuario` grava `senha` como recebida; `login_usuario` compara a senha em SQL (`WHERE email = ... AND senha = ...`); o seed grava "admin123", "123456", "senha123" em claro.
Impact: Vazamento do banco (ou do endpoint #5 / `/admin/query`) expõe todas as credenciais; impossível migrar para comparação segura sem hash.
Recommendation: Hash com salt (werkzeug `generate_password_hash`/`check_password_hash`), login buscando por e-mail e verificando o hash na aplicação; seed com hashes (P-05).

### #4 [CRITICAL] Segredo hardcoded e devolvido pela API (AP-01)
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está literal no código e o mesmo valor é retornado no JSON de `GET /health` (`"secret_key": "minha-chave-super-secreta-123"`).
Impact: Qualquer pessoa com acesso ao repositório ou ao endpoint público obtém a chave (forja de sessões/assinaturas); rotação exige deploy.
Recommendation: Ler `SECRET_KEY` de variável de ambiente via módulo de configuração, com `.env.example` sem segredo real, e removê-la da resposta do health (P-01).

### #5 [CRITICAL] Exposição de dados sensíveis em respostas e logs (AP-06)
File: models.py:83, models.py:99, controllers.py:285-289, controllers.py:179, controllers.py:182
Description: `GET /usuarios` e `GET /usuarios/<id>` serializam o campo `"senha"`; `GET /health` devolve `db_path`, `debug` e `secret_key`; o login faz `print` do e-mail em sucesso e falha. Severidade elevada de HIGH para CRITICAL: senhas e segredo de infraestrutura expostos em endpoints sem autenticação.
Impact: Qualquer cliente lista as senhas de todos os usuários e a configuração interna da aplicação.
Recommendation: Serializar usuário sem `senha` (to_dict público), reduzir o health a status/contagens e remover dados sensíveis dos logs (P-06).

### #6 [CRITICAL] God File — models.py concentra SQL e regra de negócio de 4 domínios (AP-03)
File: models.py:4-314, app.py:6-88
Description: `models.py` (314 linhas) mistura acesso a dados e regras de produtos, usuários/login, pedidos (cálculo de total, checagem e baixa de estoque) e relatórios (faixas de desconto em `relatorio_vendas`); `app.py` acumula configuração, registro de todas as rotas, handlers de admin com SQL direto e bootstrap do banco.
Impact: Qualquer mudança toca arquivos centrais com alto risco de regressão; impossível testar domínios isoladamente.
Recommendation: Quebrar por domínio em models/controllers/views (Blueprints) com composition root `create_app()` (P-03).

### #7 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-288
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` fixos no código; `CORS(app)` sem origens restritas; health declara `"ambiente": "producao"` com `"debug": True`.
Impact: Werkzeug debugger exposto na rede = execução remota de código; qualquer origem pode chamar a API pelo navegador; porta fixa conflita com o AirPlay no macOS.
Recommendation: Ler DEBUG/HOST/PORT/CORS_ORIGINS da configuração por ambiente, com padrões seguros (P-01).

### #8 [HIGH] Autenticação ausente — login não emite credencial e rotas sensíveis são públicas (AP-11)
File: controllers.py:167-186, app.py:18-28
Description: `login` apenas devolve os dados do usuário (sem token/sessão), e nenhuma rota verifica identidade: `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status` e `GET /relatorios/vendas` (relatório financeiro) ficam abertos; `POST /pedidos` aceita qualquer `usuario_id` do body.
Impact: Qualquer cliente altera status de pedidos, cria pedidos em nome de outros e lê o faturamento.
Recommendation: Introduzir middleware de autenticação/autorização (no mínimo `require_admin` por token de configuração nas rotas administrativas), preservando o contrato das demais (P-13).

### #9 [HIGH] Criação de pedido e exclusão de produto sem transação / integridade (AP-10)
File: models.py:133-169, models.py:65-70
Description: `criar_pedido` verifica estoque num laço (139-146) e só depois insere pedido, itens e faz `UPDATE produtos SET estoque = estoque - ...` (148-166) sem BEGIN/ROLLBACK; uma falha no meio deixa pedido sem itens ou estoque parcialmente baixado, e requisições concorrentes podem vender além do estoque. `deletar_produto` apaga o produto deixando `itens_pedido` órfãos (sem FK/cascade).
Impact: Dados inconsistentes (estoque negativo, pedidos sem itens, itens apontando para produto inexistente).
Recommendation: Envolver a criação do pedido numa transação com rollback e baixa de estoque condicional (`WHERE estoque >= ?`), e tratar dependentes na exclusão (P-14).

### #10 [HIGH] Regra de negócio e efeitos colaterais em controllers/models (Fat Controller) (AP-07)
File: controllers.py:24-62, controllers.py:188-220, controllers.py:237-255, controllers.py:264-290, models.py:256-262
Description: `criar_produto` contém validação + lista de categorias válidas; `criar_pedido` dispara "ENVIANDO EMAIL/SMS/PUSH" no handler HTTP; `atualizar_status_pedido` decide notificações por status; `health_check` executa SQL direto; a regra de desconto por faixa de faturamento está na camada de dados (`relatorio_vendas`).
Impact: Regras de domínio espalhadas por camadas, impossíveis de reutilizar ou testar sem HTTP/banco.
Recommendation: Mover regras para controllers/serviços de domínio, notificações para `notification_service`, e deixar models só com persistência (P-04).

### #11 [HIGH] Conexão de banco como estado global mutável (AP-08)
File: database.py:4-11
Description: `db_connection = None` em nível de módulo + `global db_connection` em `get_db()`, com `sqlite3.connect(db_path, check_same_thread=False)` compartilhada entre todas as threads/requisições; a mesma função também cria schema e faz seed.
Impact: Condições de corrida entre requisições concorrentes, transações misturadas, impossível isolar em testes.
Recommendation: Conexão por requisição em `flask.g` com teardown, e `init_db`/seed separados (P-16).

### #12 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: app.py:3-4, app.py:49, app.py:66, controllers.py:2-3, controllers.py:266, models.py:1
Description: Rotas e controllers importam o módulo `models` e `database.get_db` concretos diretamente; `app.py` e `controllers.health_check` usam o cursor sem passar por camada de dados; não há `create_app()` para montar dependências.
Impact: Não é possível trocar banco/configuração em testes sem monkeypatch; dependências circulares de fato entre camadas.
Recommendation: Composition root `create_app(config)` montando Blueprints e acesso a dados, com controllers dependendo de models por domínio (P-04).

### #13 [MEDIUM] Queries N+1 (AP-13)
File: models.py:177-199, models.py:209-231, models.py:239-254, models.py:139-146
Description: `get_pedidos_usuario` e `get_todos_pedidos` fazem, para cada pedido, uma query em `itens_pedido` (`cursor2`) e, para cada item, outra em `produtos` (`cursor3`); `relatorio_vendas` faz 5 consultas separadas (`COUNT`/`SUM`) que cabem num `GROUP BY`; `criar_pedido` busca o produto 2 vezes por item.
Impact: Número de queries cresce com pedidos × itens; lentidão em `GET /pedidos` com volume.
Recommendation: JOIN de `itens_pedido` com `produtos` em uma query agrupando em memória e agregação única no relatório (P-08).

### #14 [MEDIUM] Validação de entrada ausente, incompleta ou duplicada (AP-14)
File: controllers.py:28-54, controllers.py:72-90, controllers.py:157-158, controllers.py:169-171, controllers.py:195-201, controllers.py:239-245
Description: Regras de produto copiadas entre criar e atualizar, mas o update não valida categoria nem tamanho do nome; tipos não validados (`preco < 0` com string → TypeError → 500); `login` e `atualizar_status_pedido` chamam `dados.get` sem checar body `None` (500); itens do pedido sem `produto_id`/`quantidade` geram KeyError (500) e quantidade ≤ 0 é aceita; e-mail sem validação de formato nem unicidade; status atualizado sem verificar se o pedido existe (200 para id inexistente).
Impact: Erros 500 para entradas inválidas, dados inconsistentes e regras divergentes entre create/update.
Recommendation: Centralizar validadores por domínio em `utils/validators` reutilizados por create/update, retornando 400 (P-10).

### #15 [MEDIUM] Error handling inconsistente (AP-15)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78, models.py:143, models.py:145
Description: Cada handler repete `except Exception as e: return jsonify({"erro": str(e)}), 500`, devolvendo a mensagem interna ao cliente; `criar_pedido` no model sinaliza erro com dict `{"erro": ...}` em vez de exceção; não existe `@app.errorhandler` central.
Impact: Vazamento de detalhes internos (SQL, paths), código repetido e formato de erro inconsistente.
Recommendation: Exceções de domínio + error handler central que mapeia para JSON e loga o erro (P-07).

### #16 [MEDIUM] Duplicação de código (AP-18)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-46, controllers.py:72-90
Description: Mapeamento row→dict de produto repetido 3 vezes e de usuário 2 vezes; `get_pedidos_usuario` e `get_todos_pedidos` são quase idênticas (diferem só no WHERE); validação de produto duplicada entre `criar_produto` e `atualizar_produto`.
Impact: Correções precisam ser replicadas e divergem (ex.: update sem validação de categoria).
Recommendation: Funções `to_dict` por entidade, uma única consulta de pedidos com filtro opcional e validador compartilhado (P-12).

### #17 [LOW] print como mecanismo de log (AP-21)
File: app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250
Description: 19 chamadas `print(...)` para eventos, erros e "notificações" simuladas (ex.: "ENVIANDO EMAIL: Pedido ...").
Impact: Sem nível, timestamp ou destino configurável; logs de PII (e-mail) misturados com stdout.
Recommendation: Usar `logging` com logger por módulo (P-15).

### #18 [LOW] Magic numbers / strings (AP-19)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, database.py:5, app.py:88, controllers.py:285-287
Description: Faixas `10000`/`5000`/`1000` e percentuais `0.1`/`0.05`/`0.02` do desconto; limites de nome `2`/`200`; listas literais de categorias e status; `"loja.db"`, porta `5000`, `"1.0.0"` e `"producao"` repetidos.
Impact: Regras de negócio escondidas e duplicadas; mudança exige caçar literais.
Recommendation: Constantes nomeadas em `utils/constants` e valores de ambiente na configuração (P-12).

### #19 [LOW] Nomenclatura ruim (AP-20)
File: models.py:24, models.py:187, models.py:191, models.py:219, models.py:223, controllers.py:56, controllers.py:160
Description: Parâmetros/variáveis chamados `id` (sombreiam o builtin) e cursores numerados `cursor2`/`cursor3`; `prod` para produto.
Impact: Leitura mais difícil e risco de bugs por sombreamento.
Recommendation: Nomes descritivos (`produto_id`, `itens_cursor`) internamente, sem alterar o contrato da API (P-15).

### #20 [LOW] Imports não usados (AP-22)
File: models.py:2, database.py:2
Description: `import sqlite3` em models.py e `import os` em database.py não são usados.
Impact: Ruído e dependências falsas entre módulos.
Recommendation: Remover imports mortos (P-15).

================================
Total: 20 findings
================================
```

## Deprecated APIs
Nenhuma API deprecated encontrada para Python 3.x + Flask 3.1.1 / sqlite3 (sem `before_first_request`, `JSONEncoder`, `utcnow` ou API Query legada).

| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| — | — | — |

## Errata (code review posterior à execução)
No finding #1, o exemplo de string que quebra a query foi corrigido.

## Proposed MVC structure (preview da Fase 3)
```
code-smells-project/
├── app.py                          # entry point fino: create_app() + run com host/port/debug da config
├── requirements.txt
├── .env.example
└── src/
    ├── app.py                      # composition root create_app(), registra Blueprints e error handler
    ├── config/settings.py          # SECRET_KEY, DEBUG, HOST, PORT, DB_PATH, CORS_ORIGINS, ADMIN_TOKEN
    ├── database.py                 # conexão por request (flask.g), init_db + seed com hashes
    ├── models/                     # produto_model, usuario_model, pedido_model, relatorio_model (SQL parametrizado)
    ├── controllers/                # produto, usuario, pedido, relatorio, admin, health
    ├── services/notification_service.py
    ├── views/                      # Blueprints por domínio (produto_routes, usuario_routes, pedido_routes, ...)
    ├── middlewares/                # error_handler.py, auth.py (require_admin)
    └── utils/                      # validators.py, constants.py
```

Phase 2 complete. Report saved to ../reports/audit-project-1.md.
Proceed with refactoring (Phase 3)? [y/n]
