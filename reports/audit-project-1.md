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
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: Praticamente todo acesso a dados monta SQL por concatenação com valores vindos do request, ex.: "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" (login), "INSERT INTO produtos ... VALUES ('" + nome + "', '" + descricao + "', ..." e o filtro de busca "nome LIKE '%" + termo + "%'" / "categoria = '" + categoria + "'".
Impact: Bypass de login com `' OR '1'='1' --`, leitura de qualquer tabela (incluindo senhas) via `GET /produtos/busca?q=`, alteração/destruição de dados via POST/PUT de produtos e usuários; nomes com apóstrofo (ex.: "Monitor 27''") quebram INSERT/UPDATE com 500.
Recommendation: Usar queries parametrizadas com placeholders `?` e tupla de parâmetros em toda a camada de models; montar filtros dinâmicos acumulando cláusulas + lista de params (P-02).

### #2 [CRITICAL] Endpoints administrativos destrutivos sem autenticação + SQL arbitrário (AP-04, AP-02)
File: app.py:47-57, app.py:59-78
Description: `POST /admin/reset-db` executa "DELETE FROM itens_pedido/pedidos/produtos/usuarios" sem nenhuma verificação; `POST /admin/query` executa `cursor.execute(query)` com o campo `sql` do body, inclusive escritas (`db.commit()`), também sem autenticação.
Impact: Qualquer cliente anônimo apaga a base inteira ou executa SQL arbitrário (DROP TABLE, UPDATE de senhas, exfiltração completa).
Recommendation: Proteger com decorator `require_admin` (token `ADMIN_TOKEN` da config via `X-Admin-Token`/`Authorization: Bearer`), mover o SQL para model/controller e restringir `/admin/query` a um único SELECT (P-13).

### #3 [CRITICAL] Credenciais / segredos hardcoded e expostos por endpoint (AP-01, AP-06)
File: app.py:7, controllers.py:285-289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` literal no código; o mesmo segredo é devolvido publicamente por `GET /health` no campo `"secret_key"`, junto de `"db_path": "loja.db"`, `"debug": True` e `"ambiente": "producao"`.
Impact: Qualquer pessoa com acesso ao repositório ou a `/health` obtém a chave de assinatura de sessões/tokens do Flask e detalhes da infraestrutura; rotação exige deploy.
Recommendation: Ler `SECRET_KEY` de variável de ambiente via `config/settings.py`, documentar em `.env.example`, e remover `secret_key`/`db_path`/`debug` da resposta do health (P-01, P-06).

### #4 [CRITICAL] Senhas armazenadas e comparadas em texto puro (AP-05)
File: models.py:109-111, models.py:126-129, database.py:75-83
Description: `criar_usuario` grava `senha` exatamente como recebida; `login_usuario` compara a senha dentro do SQL ("... AND senha = '" + senha + "'"); o seed insere "admin123", "123456", "senha123" em claro. Caminho de autenticação → mantém CRITICAL.
Impact: Vazamento do banco (ou via findings #1, #2, #5) expõe todas as senhas reutilizáveis dos usuários; comparação em SQL combina com SQL Injection para bypass de login.
Recommendation: Gravar hash forte (`werkzeug.security.generate_password_hash`), buscar o usuário por e-mail e validar com `check_password_hash` no model; seed grava hash das mesmas senhas de exemplo (P-05).

### #5 [CRITICAL] Senhas devolvidas pela API (AP-06)
File: models.py:79-86, models.py:95-102, controllers.py:128-144
Description: `get_todos_usuarios` e `get_usuario_por_id` incluem `"senha": row["senha"]` no dict serializado, devolvido por `GET /usuarios` e `GET /usuarios/<id>`. Severidade elevada de HIGH para CRITICAL: endpoints sem autenticação e o dado é credencial.
Impact: Qualquer cliente anônimo lista e-mails + senhas de todos os usuários (incluindo o admin).
Recommendation: Serialização segura no model (`to_dict` sem `senha`), nunca devolver hash/senha (P-06).

### #6 [CRITICAL] God File / camadas misturadas (AP-03)
File: models.py:1-314, database.py:4-86, app.py:6-88
Description: `models.py` (314 linhas) concentra SQL e regras de 4 domínios (produtos, usuários, pedidos, relatórios), incluindo regra de negócio de desconto por faixa de faturamento (models.py:256-262) e orquestração de pedido/estoque (models.py:133-169); `database.py` mistura conexão, criação de schema e seed; `app.py` mistura configuração, registro de rotas e handlers com SQL inline (`/admin/*`).
Impact: Nenhuma camada pode ser testada ou alterada isoladamente; qualquer mudança em um domínio arrisca os demais; não há lugar claro para regra de negócio.
Recommendation: Separar em `src/config`, `src/models/<entidade>_model.py`, `src/controllers/<domínio>_controller.py`, `src/views/<domínio>_routes.py` (Blueprints), `src/middlewares`, composition root `create_app()` (P-03).

### #7 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-288
Description: `app.config["DEBUG"] = True` e `app.run(host="0.0.0.0", port=5000, debug=True)` fixos no código; `CORS(app)` sem restrição de origens; o health declara `"ambiente": "producao"` com debug ligado.
Impact: Werkzeug debugger exposto em todas as interfaces permite execução remota de código; CORS aberto permite que qualquer site chame a API a partir do navegador da vítima.
Recommendation: Ler `DEBUG` (default false), `HOST`, `PORT` (default 5000) e `CORS_ORIGINS` da config (P-01).

### #8 [HIGH] Criação de pedido sem transação / integridade comprometida (AP-10)
File: models.py:133-169, models.py:65-70
Description: `criar_pedido` verifica estoque num loop (139-146) e só depois insere pedido, itens e baixa estoque em passos separados (148-166) sem `BEGIN/ROLLBACK`; uma exceção no meio deixa pedido sem itens ou estoque parcialmente baixado; não há checagem atômica do estoque (race condition entre requests concorrentes na conexão compartilhada). `deletar_produto` apaga o produto deixando `itens_pedido` órfãos.
Impact: Pedidos inconsistentes, estoque negativo sob concorrência, histórico de pedidos com produtos "Desconhecido".
Recommendation: Executar toda a criação do pedido em uma transação (`with conn:`), com rollback em erro e baixa de estoque condicional (`WHERE estoque >= ?`) (P-14).

### #9 [HIGH] Regra de negócio e efeitos colaterais na camada HTTP (AP-07)
File: controllers.py:24-62, controllers.py:64-96, controllers.py:188-220, controllers.py:237-255, controllers.py:264-292, app.py:47-78
Description: Handlers HTTP leem `request` e ao mesmo tempo validam, aplicam regra de domínio (lista de categorias válidas, transições de status) e disparam efeitos colaterais de negócio ("ENVIANDO EMAIL/SMS/PUSH" em 208-210, notificações de aprovação/cancelamento em 247-250); `health_check` e os handlers `/admin/*` executam SQL diretamente.
Impact: Regras não reutilizáveis nem testáveis sem HTTP; notificações acopladas ao controller; impossível trocar o canal de notificação.
Recommendation: Rotas (Blueprints) só extraem parâmetros e serializam; controllers recebem dados já extraídos e orquestram models; notificações vão para `services/notification_service.py` (P-04).

### #10 [HIGH] Autenticação ausente (AP-11)
File: controllers.py:167-186, app.py:18-28
Description: `POST /login` apenas devolve os dados do usuário, sem emitir token/sessão; nenhum endpoint verifica identidade — `GET /usuarios`, `GET /pedidos` (todos os pedidos), `PUT /pedidos/<id>/status` e `GET /relatorios/vendas` (faturamento) são públicos.
Impact: Qualquer cliente altera status de qualquer pedido e lê dados financeiros e pessoais de todos os clientes.
Recommendation: Proteger relatórios administrativos com `require_admin`; para os demais endpoints de negócio, registrar como recomendação a introdução de token assinado sem quebrar o contrato atual (P-13).

### #11 [HIGH] Estado global mutável / conexão singleton compartilhada (AP-08)
File: database.py:4-11
Description: `db_connection = None` em nível de módulo, inicializada com `global db_connection` e `sqlite3.connect(db_path, check_same_thread=False)`, compartilhada por todas as threads do servidor; `db_path = "loja.db"` fixo.
Impact: Concorrência sem isolamento (transações de requests diferentes se misturam no mesmo cursor/commit), impossível apontar outro banco em testes.
Recommendation: Conexão por request via `flask.g` + `teardown_appcontext`, caminho do banco vindo da config (P-16).

### #12 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: controllers.py:2-3, controllers.py:266, app.py:3-4, app.py:49, app.py:66, models.py:1, models.py:5
Description: Controllers importam `models` e `database.get_db` concretos; `app.py` chama `get_db()` direto nos handlers; cada função de model obtém a conexão global por conta própria (`db = get_db()`), sem possibilidade de injeção.
Impact: Não há como substituir banco ou serviços em teste sem monkeypatch; dependências escondidas em todo o código.
Recommendation: Composition root `create_app()` registra a conexão (via config/`flask.g`) e Blueprints; models recebem a conexão por parâmetro/accessor único; serviços injetados nos controllers (P-04).

### #13 [MEDIUM] Validação de entrada ausente, incompleta e duplicada (AP-14)
File: controllers.py:28-54, controllers.py:72-90, controllers.py:150-158, controllers.py:169-171, controllers.py:195-201, controllers.py:239-240, models.py:139-146, app.py:61-62
Description: `login` e `atualizar_status_pedido` chamam `dados.get(...)` sem checar `None` (body vazio → 500); `preco < 0` com string → TypeError 500; update não valida tamanho do nome nem categoria (regras divergentes do create, copiadas à mão); itens do pedido não são validados (`item["produto_id"]` ausente → KeyError 500, `quantidade` ≤ 0 aceita e aumenta o estoque); e-mail sem validação de formato; `/admin/query` faz `dados.get` sem checar None.
Impact: Erros 500 para entradas inválidas, dados inconsistentes (quantidade negativa), regras divergentes entre create e update.
Recommendation: Centralizar validadores em `utils/validators.py` usados por create/update/pedido; devolver 400 com mensagem de validação (P-10).

### #14 [MEDIUM] Error handling inconsistente e vazamento de detalhes (AP-15)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78, models.py:143, models.py:145
Description: Cada handler repete `except Exception as e: return jsonify({"erro": str(e)}), 500`, devolvendo mensagens internas ao cliente; não há `@app.errorhandler`; `models.criar_pedido` sinaliza erro de domínio retornando `{"erro": ...}` em vez de lançar exceção.
Impact: Vazamento de detalhes internos (SQL, nomes de tabela), código repetido em 17 lugares, erros de domínio misturados com valores de retorno.
Recommendation: Exceções de domínio (`ValidationError`, `NotFoundError`) + error handler central que produz `{"erro": ...}` e 500 genérico com detalhe só no log (P-07).

### #15 [MEDIUM] Queries N+1 e consultas redundantes (AP-13)
File: models.py:177-199, models.py:209-231, models.py:139-141, models.py:154-156, models.py:239-254
Description: Para cada pedido, `cursor2` busca itens e, para cada item, `cursor3` busca o nome do produto; `criar_pedido` consulta cada produto duas vezes; `relatorio_vendas` faz 5 queries separadas (COUNT, SUM, 3× COUNT por status) que caberiam em um único `GROUP BY`/agregação condicional.
Impact: Nº de queries cresce com pedidos × itens; listagem de pedidos degrada linearmente com o volume.
Recommendation: Um `JOIN itens_pedido/produtos` com `WHERE pedido_id IN (...)` agrupado em memória; agregação única no relatório (P-08).

### #16 [MEDIUM] Duplicação de código (AP-18)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: Mapeamento row→dict de produto repetido 3×, de usuário 2×; `get_pedidos_usuario` e `get_todos_pedidos` são idênticas exceto pelo WHERE; bloco de validação de produto copiado entre criar e atualizar.
Impact: Correções precisam ser feitas em N lugares (ex.: remover `senha` exige editar 2 funções); divergência já ocorreu entre create e update.
Recommendation: Funções `_row_to_dict`/`to_dict` únicas por entidade, uma query de pedidos parametrizada por filtro opcional, validador compartilhado (P-12).

### #17 [LOW] print como mecanismo de log (AP-21)
File: app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250
Description: `print("Login bem-sucedido: " + email)`, `print("ERRO: " + str(e))` etc. espalhados pelo código, inclusive registrando e-mails de usuários.
Impact: Sem níveis, sem destino configurável, PII em stdout.
Recommendation: Usar `logging.getLogger(__name__)` com níveis adequados; não logar PII (P-15).

### #18 [LOW] Magic numbers / strings (AP-19)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, database.py:5, controllers.py:287, app.py:85, app.py:88, app.py:36, controllers.py:285
Description: Faixas `10000`/`5000`/`1000` e percentuais `0.1`/`0.05`/`0.02` do desconto; limites de nome `2`/`200`; lista de categorias e de status de pedido literais; `"loja.db"`, porta `5000` e versão `"1.0.0"` repetidos.
Impact: Regras de negócio escondidas e duplicadas; mudar uma faixa ou status exige caçar literais.
Recommendation: Constantes nomeadas em `utils/constants.py` e valores de infraestrutura na config (P-12).

### #19 [LOW] Nomenclatura ruim (AP-20)
File: controllers.py:14, controllers.py:56, controllers.py:160, models.py:24, models.py:54, models.py:65, models.py:89, models.py:187-192, models.py:219-224
Description: Parâmetro/variável `id` sombreando o builtin em vários handlers e models; cursores numerados `cursor2`/`cursor3`; `models.py` tem nome enganoso (contém regra de negócio de relatórios, não só entidades).
Impact: Legibilidade reduzida e risco de bugs sutis ao usar `id()`.
Recommendation: Renomear internamente (`produto_id`, `usuario_id`, `itens_cursor`) sem alterar o contrato (P-15).

### #20 [LOW] Imports não usados (AP-22)
File: database.py:2, models.py:2
Description: `import os` em database.py e `import sqlite3` em models.py nunca são usados.
Impact: Ruído e falsa impressão de dependência.
Recommendation: Remover os imports (P-15).

================================
Total: 20 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| — | Nenhuma API deprecated encontrada para Python 3.13 / Flask 3.1.1 / flask-cors 5.0.1 | — |

## Proposed MVC structure (preview da Fase 3)
```
code-smells-project/
├── app.py                          # entry point fino: create_app() + run(host/port/debug da config)
├── requirements.txt
├── .env.example
└── src/
    ├── app.py                      # composition root: create_app()
    ├── config/settings.py          # SECRET_KEY, ADMIN_TOKEN, DB_PATH, HOST, PORT, DEBUG, CORS_ORIGINS
    ├── database.py                 # conexão por request (flask.g), init_db + seed (senhas com hash)
    ├── models/                     # produto_model.py, usuario_model.py, pedido_model.py, relatorio_model.py (SQL parametrizado)
    ├── controllers/                # produto, usuario, pedido, relatorio, admin, health
    ├── services/notification_service.py
    ├── views/                      # Blueprints: produto_routes, usuario_routes, pedido_routes, relatorio_routes, admin_routes, health_routes
    ├── middlewares/                # error_handler.py, auth.py (require_admin)
    └── utils/                      # validators.py, constants.py, errors.py
```

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
