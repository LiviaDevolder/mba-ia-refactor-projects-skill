# Architecture Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-24

## Summary
CRITICAL: 7 | HIGH: 6 | MEDIUM: 3 | LOW: 4

## Findings

### #1 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297
Description: Todo o SQL é montado por concatenação, ex.: "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" no login e "nome LIKE '%" + termo + "%'" na busca.
Impact: Login como admin sem senha com `' OR '1'='1' --`, leitura de qualquer tabela pela busca e escrita adulterada pelo cadastro. Um apóstrofo legítimo no nome já quebra a requisição.
Recommendation: Usar placeholders `?` com parâmetros separados em todo acesso a dados, inclusive nos filtros dinâmicos da busca (P-02).

### #2 [CRITICAL] Endpoints administrativos e destrutivos sem autenticação (AP-04)
File: app.py:14-16, app.py:26, app.py:28, app.py:30, app.py:47-57, app.py:59-78, controllers.py:269-283
Description: `/admin/query` executa o SQL recebido em `dados.get("sql")`; `/admin/reset-db` apaga as quatro tabelas; criar, alterar e apagar produto, mudar status de pedido e ler o relatório de vendas não pedem credencial; o `/health` publica a contagem de produtos, usuários e pedidos.
Impact: Qualquer pessoa na rede lê, altera ou apaga o banco inteiro, muda o catálogo e os pedidos e vê números do negócio.
Recommendation: Remover a rota `/admin/query` e o seu handler; exigir admin (token do usuário admin ou `ADMIN_TOKEN`) em `/admin/reset-db`, em `POST`, `PUT` e `DELETE` de `/produtos`, em `PUT /pedidos/<id>/status` e em `GET /relatorios/vendas`; retirar as contagens da resposta pública do `/health` (P-13).

### #3 [CRITICAL] Autenticação ausente sobre dados de usuários e pedidos (AP-11)
File: app.py:18-19, app.py:23-25, controllers.py:176-180, controllers.py:188-203, controllers.py:222-235
Description: O login não emite token e nenhuma rota verifica identidade: `GET /usuarios`, `GET /usuarios/<id>`, `GET /pedidos` e `GET /pedidos/usuario/<id>` são públicos, e `POST /pedidos` aceita qualquer `usuario_id` do body. Severidade elevada de HIGH para CRITICAL por estar no caminho de autenticação e exposto sem credencial.
Impact: Qualquer cliente lê e-mails e pedidos de todos e cria pedidos em nome de outra pessoa.
Recommendation: Emitir no login um token assinado com expiração no campo `token`; exigir admin em `GET /usuarios`; exigir o próprio usuário ou admin em `GET /usuarios/<id>`, `GET /pedidos/usuario/<id>` e `POST /pedidos`; exigir token em `GET /pedidos` e devolver a quem não é admin só os próprios pedidos; recusar com 403 o campo `tipo` no cadastro feito por quem não é admin (P-13).

### #4 [CRITICAL] Senhas armazenadas e comparadas em texto puro (AP-05)
File: database.py:75-83, models.py:109-111, models.py:126-129
Description: O seed e o cadastro gravam `senha` como veio (ex.: `"admin123"`), e o login compara a senha dentro do `WHERE`.
Impact: Um vazamento do banco entrega todas as senhas, inclusive a do admin.
Recommendation: Gravar `generate_password_hash` no cadastro e no seed; buscar o usuário por e-mail e validar com `check_password_hash`; converter no boot as senhas em texto puro de um banco já existente; semear os usuários de exemplo só com `SEED_DATABASE=true` (P-05).

### #5 [CRITICAL] Exposição de senhas, segredo e dados internos em respostas e logs (AP-06)
File: models.py:83, models.py:99, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:287-289
Description: `GET /usuarios` e `GET /usuarios/<id>` devolvem o campo `senha`; o `/health` devolve `db_path`, `debug` e `secret_key`; o e-mail do usuário vai para o log no cadastro e no login. Severidade elevada de HIGH para CRITICAL porque senhas e segredo saem sem autenticação.
Impact: Uma única requisição anônima entrega todas as senhas e a chave que assina sessões.
Recommendation: Remover `senha` da serialização de usuário; remover `secret_key`, `db_path` e `debug` do `/health`; registrar no log o id do usuário em vez do e-mail (P-06).

### #6 [CRITICAL] Segredo hardcoded no código (AP-01)
File: app.py:7, controllers.py:289
Description: `SECRET_KEY` = `"minha-chave-super-secreta-123"` está literal no código e repetida na resposta do `/health`.
Impact: Quem lê o repositório forja qualquer assinatura feita com a chave; trocá-la exige novo deploy.
Recommendation: Ler `SECRET_KEY` do ambiente, gerando uma chave aleatória quando ausente; remover o literal dos dois arquivos; documentar a variável vazia no `.env.example` (P-01).

### #7 [CRITICAL] God File: models.py concentra quatro domínios e as regras de negócio (AP-03)
File: models.py:1-314, app.py:47-78
Description: `models.py` reúne SQL, serialização e regra de produtos, usuários, pedidos e relatório de vendas; `app.py` mistura configuração, rotas e SQL.
Impact: Qualquer mudança toca o arquivo de todos os domínios e nada é testável isoladamente.
Recommendation: Quebrar em model, controller e rotas por domínio dentro de `src/`; deixar `app.py` só como entry point (P-03).

### #8 [HIGH] Escrita sem transação e integridade referencial quebrada (AP-10)
File: models.py:65-70, models.py:133-169, database.py:36-53
Description: `criar_pedido` confere o estoque em um laço e baixa em outro, sem rollback; o mesmo produto repetido nos itens passa na conferência; `deletar_produto` apaga o produto citado em `itens_pedido`; nenhuma tabela declara FK.
Impact: Estoque negativo em pedidos concorrentes, pedido gravado pela metade em caso de erro e itens apontando para produtos inexistentes.
Recommendation: Criar o pedido numa única transação com `UPDATE ... WHERE estoque >= ?`; transformar o `DELETE` de produto em soft delete (`ativo = 0`), ocultando inativos das leituras e de pedidos novos; declarar FKs nas tabelas e ligar `PRAGMA foreign_keys = ON` (P-14).

### #9 [HIGH] Validação de entrada ausente e incompleta (AP-14)
File: controllers.py:43-54, controllers.py:87-90, controllers.py:118-121, controllers.py:153-160, controllers.py:169-171, controllers.py:196-203, controllers.py:239-245, models.py:139-146
Description: `quantidade` negativa é aceita; `preco` não numérico gera 500; o update não valida nome nem categoria; `usuario_id` inexistente e e-mail repetido são gravados; status de pedido inexistente responde 200. Severidade elevada de MEDIUM para HIGH por atingir a criação de pedidos sem autenticação.
Impact: Pedido com total negativo que aumenta o estoque, dados incoerentes no banco e erros 500 provocados pelo cliente.
Recommendation: Centralizar validadores de tipo, mínimo e máximo para preço, estoque, quantidade, textos e número de itens; usar as mesmas regras em criar e atualizar produto; exigir `usuario_id` existente; responder 409 a e-mail repetido e 404 a pedido inexistente; responder 400 a body inválido, profundo ou com número não finito e 413 a corpo grande (P-10).

### #10 [HIGH] Configuração de execução insegura (AP-12)
File: app.py:8-9, app.py:88, controllers.py:286
Description: `DEBUG = True`, `app.run(host="0.0.0.0", port=5000, debug=True)` e `CORS(app)` sem origens, num ambiente que se declara `"producao"`.
Impact: O debugger do Werkzeug fica acessível pela rede e permite execução de código; qualquer site chama a API pelo navegador.
Recommendation: Ler da configuração `DEBUG` (padrão `false`), `HOST` (padrão `127.0.0.1`), `PORT` (padrão 5000) e `CORS_ORIGINS` (vazio não libera nenhuma origem) (P-01).

### #11 [HIGH] Regra de negócio nos controllers e models (AP-07)
File: controllers.py:24-62, controllers.py:64-96, controllers.py:188-220, controllers.py:247-250, models.py:137-146, models.py:256-262
Description: Controllers fazem parsing HTTP, validação e disparo simulado de e-mail, SMS e push; o cálculo de total, estoque e desconto por faixa de faturamento está no model.
Impact: A regra não pode ser testada sem HTTP e banco, e muda junto com o transporte.
Recommendation: Deixar as rotas só com HTTP; mover os casos de uso para controllers por domínio; mover as notificações para um `NotificationService` injetado (P-04).

### #12 [HIGH] Conexão global mutável compartilhada entre requisições (AP-08)
File: database.py:4-11
Description: `db_connection` é variável de módulo preenchida com `global` e aberta com `check_same_thread=False`.
Impact: Requisições concorrentes dividem a mesma transação: o commit de uma persiste escrita incompleta de outra.
Recommendation: Abrir uma conexão por request em `flask.g`, fechada no teardown; remover o `global` e o `check_same_thread=False` (P-16).

### #13 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: app.py:3-4, app.py:49, app.py:66, controllers.py:2-3, controllers.py:266-274, models.py:1
Description: Controllers e rotas importam `models` e `get_db` diretamente; `health_check` executa SQL dentro do controller.
Impact: Não há como trocar o banco ou um serviço em teste sem monkeypatch.
Recommendation: Criar `create_app()` como composition root que injeta conexão nos models, models e serviços nos controllers e controllers nas rotas; tirar todo SQL dos controllers (P-04).

### #14 [MEDIUM] Error handling repetido que devolve o erro interno ao cliente (AP-15)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78
Description: Cada handler repete `except Exception as e` e responde `str(e)`; não há `errorhandler` central.
Impact: Mensagens do SQLite revelam o schema e ajudam a explorar o banco; respostas de erro do framework saem em HTML.
Recommendation: Criar exceções de domínio e um error handler central no formato `{"erro": ...}`; responder 500 com mensagem genérica e registrar o detalhe no log (P-07).

### #15 [MEDIUM] Queries N+1 e contagens repetidas (AP-13)
File: models.py:187-199, models.py:219-231, models.py:239-254
Description: Para cada pedido há uma query de itens (`cursor2`) e para cada item uma do nome do produto (`cursor3`); o relatório faz cinco consultas separadas.
Impact: O número de queries cresce com pedidos e itens.
Recommendation: Carregar pedidos, itens e nomes com um JOIN; agregar o relatório numa consulta com `GROUP BY status` (P-08).

### #16 [MEDIUM] Código duplicado (AP-18)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-46, controllers.py:72-90
Description: O mapeamento de produto aparece três vezes, o de usuário duas, `get_pedidos_usuario` e `get_todos_pedidos` são quase idênticas e a validação de produto é copiada.
Impact: Correções precisam ser repetidas e divergem, como já ocorre entre criar e atualizar.
Recommendation: Criar um serializador por entidade, uma única consulta de pedidos com filtro opcional por usuário e um único validador de produto (P-12).

### #17 [LOW] Magic numbers e strings soltos (AP-19)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, database.py:5, app.py:88
Description: Faixas `10000`/`5000`/`1000`, limites `2`/`200`, listas de categorias e status, `"loja.db"` e a porta `5000` aparecem literais no meio do código.
Impact: A regra fica escondida e precisa ser caçada para mudar.
Recommendation: Extrair constantes nomeadas e levar caminho do banco e porta para a configuração (P-12).

### #18 [LOW] print usado como log (AP-21)
File: app.py:56, app.py:83-86, controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250
Description: Eventos, erros e notificações são escritos com `print`.
Impact: Sem nível, formato ou filtro de log.
Recommendation: Usar `logging` com um logger por módulo (P-15).

### #19 [LOW] Nomes pouco claros (AP-20)
File: models.py:24, models.py:187, models.py:191, controllers.py:56, controllers.py:160
Description: Variáveis e parâmetros chamados `id` escondem o builtin; `cursor2` e `cursor3` não dizem o que consultam.
Impact: Leitura mais difícil e risco de uso errado do builtin.
Recommendation: Renomear para nomes de domínio (`produto_id`, `usuario_id`), preservando os campos externos da API (P-15).

### #20 [LOW] Imports não usados (AP-22)
File: models.py:2, database.py:2
Description: `import sqlite3` em `models.py` e `import os` em `database.py` não são usados.
Impact: Ruído e dependências aparentes que não existem.
Recommendation: Remover os imports (P-15).

================================
Total: 20 findings
================================
```

## Deprecated APIs
Nenhuma API deprecated encontrada para Python 3.x / Flask 3.1.1.

## Proposed MVC structure (preview da Fase 3)
```
code-smells-project/
├── app.py                      # entry point fino
├── requirements.txt
├── .env.example
└── src/
    ├── app.py                  # composition root: create_app()
    ├── config/settings.py
    ├── database.py             # conexão por request, schema, migração e seed
    ├── models/                 # produto, usuario, pedido, relatorio
    ├── controllers/            # produto, usuario, pedido, relatorio, sistema
    ├── services/               # notification_service.py
    ├── views/                  # Blueprints por domínio
    ├── middlewares/            # auth.py, error_handler.py
    └── utils/                  # errors, validators, constants
```

Phase 2 complete. Report saved to reports/audit-code-smells-project.md.
Proceed with refactoring (Phase 3)? [y/n]
