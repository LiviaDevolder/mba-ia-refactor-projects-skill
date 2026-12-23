# Architecture Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3 + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 7 | HIGH: 6 | MEDIUM: 4 | LOW: 4

## Findings

### #1 [CRITICAL] Endpoint que executa SQL arbitrário do cliente (AP-02, AP-04)
File: app.py:59-78
Description: `POST /admin/query` lê `dados.get("sql")` e passa o texto direto para `cursor.execute(query)`, com `db.commit()` para o que não for SELECT. Não há nenhuma autenticação.
Impact: Qualquer cliente na rede lê, altera ou apaga todas as tabelas (ex.: `SELECT email, senha FROM usuarios`, `UPDATE usuarios SET tipo='admin'`).
Recommendation: Remover a rota `POST /admin/query` e todo o código que só existe para ela, sem substituto (P-13).

### #2 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-161, models.py:163-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-299
Description: Queries montadas por concatenação, várias com texto do request: login (`"... WHERE email = '" + email + "' AND senha = '" + senha + "'"`), busca (`LIKE '%" + termo + "%'`), criação/edição de produto e usuário, e `item["produto_id"]` do pedido.
Impact: Login sem senha com `admin@loja.com' --`; leitura de qualquer tabela via UNION em `GET /produtos/busca?q=`; nomes com apóstrofo quebram o cadastro com 500.
Recommendation: Parametrizar todas as queries com placeholders `?`; na busca dinâmica, interpolar só cláusulas fixas e passar os valores como parâmetros (P-02).

### #3 [CRITICAL] Operações administrativas e destrutivas sem autenticação (AP-04)
File: app.py:47-57, app.py:14-16, app.py:24, app.py:26, app.py:28
Description: `POST /admin/reset-db` apaga as quatro tabelas (`DELETE FROM` sem `WHERE`) sem credencial. Também são públicos: criar/editar/apagar produto, listar todos os pedidos, mudar status de pedido e o relatório de vendas.
Impact: Um único POST anônimo destrói todos os dados da loja; qualquer cliente zera preços, aprova pedidos e lê o faturamento.
Recommendation: Exigir admin (`ADMIN_TOKEN` da config, comparado em tempo constante, e token de usuário com `tipo` admin) em `POST /admin/reset-db`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /pedidos`, `PUT /pedidos/<id>/status` e `GET /relatorios/vendas`; responder 401 sem credencial e 403 sem permissão; negar o acesso por `ADMIN_TOKEN` quando a variável não está configurada (P-13).

### #4 [CRITICAL] SECRET_KEY hardcoded e devolvida pela API (AP-01, AP-06)
File: app.py:7, controllers.py:289
Description: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` está no código, e `GET /health` devolve o mesmo valor em `"secret_key"`, sem autenticação.
Impact: Quem acessa o repositório ou `/health` obtém a chave e pode forjar qualquer dado assinado pela aplicação; trocar a chave exige deploy.
Recommendation: Ler `SECRET_KEY` do ambiente em `src/config/settings.py`; gerar chave aleatória por processo quando ela não está definida; remover `secret_key` da resposta de `/health`; deixar `SECRET_KEY` vazia no `.env.example`, com o comando para gerar (P-01, P-06).

### #5 [CRITICAL] Senhas em texto puro (AP-05)
File: models.py:109-111, models.py:126-129, database.py:75-83
Description: `criar_usuario` grava a senha como veio do request, o seed insere `admin123`, `123456` e `senha123` em texto, e o login compara a senha dentro do `WHERE`. O seed cria o admin de senha conhecida em todo banco vazio.
Impact: Qualquer leitura do banco entrega as senhas de todos os usuários; todo ambiente novo nasce com um admin de senha pública.
Recommendation: Gravar senhas com `generate_password_hash`; no login, buscar por e-mail e conferir com `check_password_hash`; gravar hash no seed, mantendo as mesmas senhas de exemplo; converter para hash, no boot, as senhas em texto puro de bancos existentes; criar os dados de exemplo só com `SEED_DATABASE=true` (P-05).

### #6 [CRITICAL] Senhas e dados pessoais expostos em respostas e logs (AP-06)
File: models.py:83, models.py:99, controllers.py:128-144, controllers.py:161, controllers.py:179, controllers.py:182
Description: `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha` em texto puro, junto de e-mail e `tipo`, sem autenticação. Cadastro e login escrevem o e-mail no stdout. Severidade elevada de HIGH para CRITICAL porque a exposição é de credenciais e é pública.
Impact: Um GET anônimo entrega e-mail e senha de todos os usuários, inclusive do admin.
Recommendation: Remover `senha` de toda serialização de usuário; exigir admin em `GET /usuarios`; exigir o próprio usuário ou admin em `GET /usuarios/<id>`; remover o e-mail dos logs, registrando só o id (P-06, P-13).

### #7 [CRITICAL] God File: models.py concentra quatro domínios (AP-03)
File: models.py:1-314
Description: Um só arquivo tem acesso a dados de produtos, usuários, pedidos e relatórios, mais regra de negócio (validação de estoque e total em 137-146, faixas de desconto em 256-262) e formatação da resposta. `app.py` também mistura configuração, rotas e SQL (47-78).
Impact: Qualquer mudança toca o mesmo arquivo; nenhuma regra pode ser testada sem banco; os domínios não evoluem separadamente.
Recommendation: Quebrar em models por domínio (produto, usuário, pedido), controllers por domínio e Blueprints em `src/views/`; deixar os models só com acesso a dados e serialização; mover SQL e rotas para fora de `app.py`; remover os arquivos `models.py`, `controllers.py` e `database.py` da raiz (P-03).

### #8 [HIGH] Autenticação ausente nas operações de usuário (AP-11)
File: controllers.py:167-186, controllers.py:188-203, controllers.py:222-227
Description: `login` valida e devolve os dados do usuário, mas não emite credencial, então nenhuma rota consegue identificar quem chama. `criar_pedido` confia no `usuario_id` do body e `GET /pedidos/usuario/<id>` é aberto.
Impact: Qualquer cliente cria pedidos em nome de outro usuário e lê o histórico de compras de terceiros.
Recommendation: Emitir no login um token assinado com expiração, no campo novo `token`; validar assinatura, expiração e existência do usuário em um middleware; exigir o próprio usuário ou admin em `POST /pedidos` e `GET /pedidos/usuario/<id>`, com 401 sem credencial e 403 para outro usuário (P-13).

### #9 [HIGH] Escrita de pedido sem transação e integridade referencial quebrada (AP-10)
File: models.py:133-169, models.py:65-70, database.py:36-53
Description: O estoque é conferido em um laço (139-146) e baixado em outro (154-166), sem condição no `UPDATE` e sem rollback em erro; a conexão é compartilhada, então a escrita parcial é confirmada pelo próximo `commit`. `quantidade` negativa passa em `produto["estoque"] < item["quantidade"]`. `DELETE FROM produtos` é físico e nenhuma tabela declara FK, embora `itens_pedido` guarde `produto_id` e `pedido_id`, e `pedidos` guarde `usuario_id`.
Impact: Requisições paralelas ou itens repetidos vendem além do estoque; quantidade negativa gera total negativo e aumenta o estoque; apagar um produto deixa itens de pedido órfãos ("Desconhecido"); pedidos podem apontar para usuário inexistente.
Recommendation: Criar pedido, itens e baixa de estoque em uma única transação com rollback; baixar estoque com `UPDATE ... WHERE id = ? AND estoque >= ?` e recusar quando nenhuma linha muda; aceitar só `quantidade` inteira maior que zero; recusar pedido de usuário inexistente; trocar a exclusão de produto por soft delete (`ativo = 0`), que some das leituras públicas e de novos pedidos; declarar FKs no schema criado para bancos novos e ligar `PRAGMA foreign_keys` em cada conexão (P-14).

### #10 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:8-9, app.py:88, controllers.py:286-288
Description: `app.run(host="0.0.0.0", port=5000, debug=True)` e `DEBUG = True` fixos, `CORS(app)` sem origens restritas, e `/health` devolve `"ambiente": "producao"`, `"db_path"` e `"debug": True`.
Impact: O debugger do Werkzeug fica acessível na rede (execução remota de código com o PIN); qualquer site chama a API pelo navegador; `/health` entrega detalhes da infraestrutura.
Recommendation: Ler `DEBUG` (padrão `false`), `HOST` (padrão `127.0.0.1`) e `PORT` (padrão `5000`) do ambiente; habilitar CORS só para as origens listadas em `CORS_ORIGINS`, sem nenhuma por padrão; remover `db_path` e `debug` da resposta de `/health`; ler `ambiente` da config (P-01, P-06).

### #11 [HIGH] Conexão de banco em estado global mutável (AP-08)
File: database.py:4-11
Description: `db_connection = None` com `global db_connection` guarda uma única conexão SQLite, aberta com `check_same_thread=False` e usada por todas as threads do servidor.
Impact: Requisições concorrentes dividem a mesma transação: o `commit` de uma confirma a escrita parcial de outra; testes não conseguem isolar o banco.
Recommendation: Abrir uma conexão por request em `flask.g` e fechá-la no teardown; ler o caminho do banco da config; separar criação de schema e seed da abertura da conexão (P-16).

### #12 [HIGH] Regra de negócio e efeitos colaterais na camada HTTP (AP-07)
File: controllers.py:24-62, controllers.py:188-220, controllers.py:237-255, controllers.py:264-292
Description: Os "controllers" recebem `request`, validam, aplicam regras (categorias válidas em 52-54, status válidos em 242), simulam envio de e-mail/SMS/push com `print` (208-210, 248-250) e, em `health_check`, executam SQL direto.
Impact: As regras só podem ser exercitadas por HTTP; trocar o canal de notificação exige editar handlers.
Recommendation: Deixar `request` e `jsonify` só na camada HTTP (`src/views/` e `src/middlewares/`); mover validação e regras de negócio, inclusive o cálculo de desconto, para controllers sem Flask; mover notificações para um `NotificationService`; mover o SQL de `health_check` para um model (P-04).
Nota (Fase 3): a primeira versão desta recomendação citava só `src/views/`. `src/middlewares/` também faz parte da camada HTTP: o finding #8 exige um middleware que leia o token do header e o #16 exige um error handler que responda JSON. Controllers, models e services não importam Flask.

### #13 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: controllers.py:2-3, models.py:1, app.py:3-4
Description: `controllers` importa os módulos `models` e `get_db` diretamente, e cada função de `models` chama `get_db()` por dentro. Não existe composition root.
Impact: Não dá para trocar banco ou models em teste sem monkeypatch.
Recommendation: Criar `create_app()` em `src/app.py` como composition root; injetar a conexão nos models e os models e services nos controllers pelo construtor (P-04, P-16).

### #14 [MEDIUM] Queries N+1 na listagem de pedidos e contagens separadas (AP-13)
File: models.py:177-200, models.py:209-232, models.py:239-254
Description: Para cada pedido há uma query de itens (`cursor2`) e, para cada item, uma query do nome do produto (`cursor3`). O relatório faz cinco consultas seguidas na mesma tabela.
Impact: 100 pedidos com 5 itens geram 601 queries por requisição.
Recommendation: Buscar pedidos, itens e nomes com um único JOIN e agrupar em memória; calcular o relatório em uma só agregação (P-08).

### #15 [MEDIUM] Validação de entrada incompleta e duplicada (AP-14)
File: controllers.py:26-54, controllers.py:66-90, controllers.py:118-121, controllers.py:153-160, controllers.py:169-171, controllers.py:195-201, controllers.py:239-245
Description: Tipos não são conferidos (`preco < 0` com string gera `TypeError`), `float(preco_min)` falha com texto, `login` e status usam `dados.get` sem checar `None`. A validação de produto é copiada no update, sem as checagens de categoria e tamanho do nome. E-mail não tem checagem de formato nem de duplicidade, e o status de pedido inexistente responde 200.
Impact: Entrada inválida vira 500; o update grava categoria que o create recusa; duas contas podem ter o mesmo e-mail.
Recommendation: Centralizar validadores em `src/utils/validators.py`, usados por create e update, com tipo, limite e finitude; normalizar e-mail e recusar duplicado com 409; responder 404 para pedido inexistente (P-10).

### #16 [MEDIUM] Error handling repetido que devolve o erro interno (AP-15)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78, models.py:143-145
Description: Todo handler repete `except Exception as e: return jsonify({"erro": str(e)}), 500`. `models.criar_pedido` devolve `{"erro": ...}` em vez de lançar exceção. Não há error handler central.
Impact: O cliente recebe detalhes do SQLite; JSON malformado vira 500 em vez de 400; a maioria dos erros não aparece no log.
Recommendation: Criar exceções de domínio e um error handler central que mantém a chave `erro`, preserva os 4xx do framework e responde 500 genérico com o detalhe só no log (P-07).

### #17 [MEDIUM] Duplicação de código (AP-18)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233
Description: O mapeamento linha → dict de produto aparece três vezes e o de usuário duas. `get_pedidos_usuario` e `get_todos_pedidos` são iguais, exceto pelo `WHERE`.
Impact: Um campo novo exige editar vários lugares, com risco de divergência.
Recommendation: Um serializador por entidade e uma única consulta de pedidos com filtro opcional (P-12).

### #18 [LOW] Magic numbers e strings (AP-19)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, controllers.py:285, app.py:36, app.py:88, database.py:5
Description: Faixas `10000/5000/1000` e taxas `0.1/0.05/0.02`, limites `2` e `200`, listas de categorias e status e versão `"1.0.0"` estão soltos na lógica.
Impact: A regra fica sem nome e difícil de localizar.
Recommendation: Constantes nomeadas em `src/utils/constants.py` (P-12).

### #19 [LOW] print como mecanismo de log (AP-21)
File: app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250
Description: Mensagens operacionais e de erro saem por `print`, sem nível, horário nem stack trace.
Impact: Não dá para filtrar nem diagnosticar erros em produção.
Recommendation: Usar o módulo `logging` com um logger por módulo (P-15).

### #20 [LOW] Nomes pouco claros (AP-20)
File: models.py:24, models.py:54, models.py:65, models.py:89, models.py:187, models.py:191, controllers.py:14, controllers.py:56, controllers.py:64, controllers.py:98, controllers.py:136, controllers.py:160
Description: `id` encobre a função built-in do Python; `cursor2` e `cursor3` não dizem o que consultam.
Impact: Leitura mais difícil e risco de confusão com o built-in.
Recommendation: Usar `produto_id`, `usuario_id` e nomes descritivos, mantendo os campos externos (P-15).

### #21 [LOW] Imports não usados (AP-22)
File: database.py:2, models.py:2
Description: `import os` em `database.py` e `import sqlite3` em `models.py` nunca são usados.
Impact: Ruído na leitura.
Recommendation: Remover os imports (P-15).

================================
Total: 21 findings
================================
```

## Deprecated APIs

Nenhuma API deprecated encontrada para Python 3 + Flask 3.1.1 (verificados `utcnow`, `utcfromtimestamp`, `before_first_request`, `flask.json.JSONEncoder` e `type(x) == ...`).

## Proposed MVC structure (preview da Fase 3)

```
code-smells-project/
├── app.py                  # entry point fino
├── requirements.txt
├── .env.example
└── src/
    ├── app.py              # composition root: create_app()
    ├── config/settings.py
    ├── database.py         # conexão por request, schema, seed
    ├── models/             # produto, usuario, pedido, sistema
    ├── controllers/        # produto, usuario (com login), pedido, relatorio, sistema
    ├── services/           # notificações, tokens
    ├── views/              # Blueprints por domínio
    ├── middlewares/        # auth, error_handler
    └── utils/              # constants, errors, validators
```

Phase 2 complete. Report saved to ../reports/audit-project-1.md.
Proceed with refactoring (Phase 3)? [y/n]
