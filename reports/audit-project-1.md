# Architecture Audit Report — code-smells-project

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python 3.x + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 4 | LOW: 4

## Findings

### #1 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:57-61, models.py:68, models.py:92, models.py:109-111, models.py:126-129, models.py:140, models.py:148-151, models.py:155, models.py:157-166, models.py:174, models.py:188, models.py:192, models.py:220, models.py:224, models.py:279-281, models.py:289-297, app.py:59-69
Description: Praticamente todo acesso a dados monta SQL por concatenação com dados do request, ex.: login_usuario faz "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'" (models.py:110); buscar_produtos concatena "LIKE '%" + termo + "%'" e "categoria = '" + categoria + "'" (models.py:291-293); atualizar_status_pedido concatena novo_status (models.py:280). Além disso, POST /admin/query executa cursor.execute(dados["sql"]) com SQL arbitrário vindo do body (app.py:62-69).
Impact: Bypass de login com `' OR '1'='1' --` (caminho de autenticação), leitura de qualquer tabela (inclusive senhas) via UNION em /produtos/busca, alteração/destruição de dados; /admin/query dá controle total do banco a qualquer cliente.
Recommendation: Queries parametrizadas com placeholders `?` em todo o acesso a dados; remover o endpoint de SQL arbitrário (P-02, P-13).

### #2 [CRITICAL] Endpoints administrativos e de escrita sem autenticação (AP-04)
File: app.py:47-57, app.py:59-78, app.py:14-16, app.py:26, app.py:28, controllers.py:195-203
Description: POST /admin/reset-db apaga as 4 tabelas com "DELETE FROM ..." sem WHERE (app.py:51-54) e POST /admin/query executa SQL do body (app.py:59-78), ambos sem nenhuma verificação. POST/PUT/DELETE /produtos, PUT /pedidos/<id>/status e GET /relatorios/vendas (faturamento) também são públicos. POST /pedidos cria pedido em nome de qualquer usuario_id recebido no body (controllers.py:195).
Impact: Qualquer cliente anônimo apaga o banco inteiro, executa SQL arbitrário, altera preços/estoque, aprova ou cancela pedidos de terceiros e lê dados financeiros.
Recommendation: Remover /admin/query; proteger reset-db, escrita de produtos, status de pedido e relatório com autenticação de admin; pedido criado para o usuário autenticado (P-13).

### #3 [CRITICAL] Senhas expostas na API sem autenticação (AP-06)
File: models.py:72-87, models.py:89-103, controllers.py:128-144
Description: get_todos_usuarios e get_usuario_por_id incluem "senha": row["senha"] no dict devolvido por GET /usuarios e GET /usuarios/<id>, rotas públicas. Severidade elevada de HIGH para CRITICAL por estar exposto sem autenticação e por as senhas estarem em texto puro (#4).
Impact: Qualquer cliente obtém e-mail e senha de todos os usuários, inclusive do admin (admin@loja.com), permitindo tomada de conta imediata.
Recommendation: Nunca serializar a senha; restringir listagem de usuários a admin e o detalhe ao próprio usuário (P-06, P-13).

### #4 [CRITICAL] Senhas armazenadas e comparadas em texto puro (AP-05)
File: database.py:31, database.py:75-83, models.py:105-111, models.py:122-129
Description: A coluna senha guarda o valor como veio: criar_usuario insere senha direto (models.py:127-128), o seed grava "admin123", "123456", "senha123" (database.py:76-78) e o login compara no SQL ("... AND senha = '" + senha + "'", models.py:110).
Impact: Vazamento do banco (ou do #1/#3) expõe todas as senhas reutilizáveis em outros serviços; comparação em SQL facilita o bypass do #1.
Recommendation: Hash com salt (werkzeug.security generate_password_hash/check_password_hash), verificação em código, seed gerando hash (P-05).

### #5 [CRITICAL] Segredo hardcoded e devolvido pelo /health (AP-01)
File: app.py:7, controllers.py:285-289
Description: app.config["SECRET_KEY"] = "minha-chave-super-secreta-123" no código, e o mesmo valor é retornado em "secret_key" na resposta pública de GET /health, junto de "db_path" e "debug": True.
Impact: Qualquer pessoa com acesso ao repositório ou à rota /health obtém a chave usada para assinar sessões/tokens; rotação exige deploy.
Recommendation: Ler SECRET_KEY de variável de ambiente (config.py + .env.example) e remover segredos/infra da resposta de health (P-01, P-06).

### #6 [CRITICAL] God File: models.py com 4 domínios e database.py com conexão+schema+seed (AP-03)
File: models.py:1-314, database.py:7-86
Description: models.py concentra acesso a dados, regra de negócio e formatação de resposta de produtos, usuários, pedidos e relatórios (ex.: criar_pedido calcula total e baixa estoque, models.py:133-169; relatorio_vendas calcula faixas de desconto, models.py:256-262). database.py mistura singleton de conexão, criação de schema e seed de dados na mesma função get_db.
Impact: Qualquer mudança em um domínio toca o mesmo arquivo; impossível testar regra de negócio sem banco real; seed roda a cada primeiro acesso em produção.
Recommendation: Quebrar por domínio em models/ (dados), services/ (regra), controllers/ e routes/, com schema e seed separados (P-03).

### #7 [HIGH] Configuração insegura de execução (AP-12)
File: app.py:8, app.py:9, app.py:88, controllers.py:286-288
Description: app.config["DEBUG"] = True e app.run(host="0.0.0.0", port=5000, debug=True) fixos; CORS(app) sem origens restritas; /health declara "ambiente": "producao" com "debug": True.
Impact: Werkzeug debugger exposto em todas as interfaces permite execução remota de código; CORS aberto permite que qualquer site chame a API a partir do navegador da vítima.
Recommendation: DEBUG, HOST, PORT e CORS_ORIGINS vindos de config/ambiente com padrões seguros (P-01).

### #8 [HIGH] Criação de pedido sem transação e exclusão de produto deixando órfãos (AP-10)
File: models.py:133-169, models.py:65-70, database.py:45-53
Description: criar_pedido verifica estoque (models.py:144) num passo e só depois faz INSERT em pedidos, INSERT em itens_pedido e UPDATE de estoque (models.py:148-166) sem BEGIN/ROLLBACK nem baixa condicional (estoque >= quantidade); uma exceção no meio deixa pedido sem itens ou estoque parcialmente baixado na conexão compartilhada. deletar_produto apaga o produto sem tratar itens_pedido.produto_id, que não tem FOREIGN KEY declarada.
Impact: Requisições concorrentes vendem além do estoque (estoque negativo); dados parciais em falha; itens de pedido apontando para produto inexistente ("Desconhecido").
Recommendation: Transação única com rollback, UPDATE condicional de estoque, FKs declaradas e bloqueio da exclusão de produto com itens (P-14).

### #9 [HIGH] Conexão global mutável compartilhada entre threads (AP-08)
File: database.py:4-11
Description: db_connection = None em nível de módulo, mutado com global db_connection e criado com sqlite3.connect(db_path, check_same_thread=False), compartilhado por todas as requisições.
Impact: Requisições concorrentes compartilham o mesmo estado de transação (um commit de uma efetiva escrita parcial de outra); impossível isolar em teste.
Recommendation: Conexão por requisição em flask.g, fechada no teardown, criada pela fábrica da aplicação (P-16).

### #10 [HIGH] Regra de negócio e SQL na camada HTTP (Fat Controller) (AP-07)
File: controllers.py:24-62, controllers.py:188-220, controllers.py:237-255, controllers.py:264-274, app.py:47-78
Description: criar_produto valida e decide regra de categoria no handler (categorias_validas, controllers.py:52); criar_pedido dispara efeitos colaterais "ENVIANDO EMAIL/SMS/PUSH" no controller (controllers.py:208-210); atualizar_status_pedido decide notificações por status (controllers.py:247-250); health_check e as rotas admin executam SQL diretamente (controllers.py:266-274, app.py:49-55, app.py:66-76).
Impact: Regra espalhada pela camada HTTP, duplicada e impossível de reutilizar/testar sem Flask; notificações acopladas à resposta.
Recommendation: Controllers finos (parse → service → resposta); regras e notificações em services; SQL só em models (P-04).

### #11 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: app.py:3-4, controllers.py:2-3, models.py:1, models.py:5
Description: controllers importa o módulo models e get_db diretamente; cada função de models chama get_db() concreto (ex.: models.py:5); app.py importa controllers e get_db no import do módulo, criando o app como global sem fábrica.
Impact: Não é possível trocar o banco (ex.: SQLite em memória para testes) nem substituir notificações sem monkeypatch; import de app já abre o banco.
Recommendation: create_app() como composition root que monta config, conexão, repositórios e services e os injeta nos controllers (P-04).

### #12 [HIGH] Autenticação ausente: login não emite credencial (AP-11)
File: controllers.py:167-186, app.py:11-30
Description: POST /login apenas devolve os dados do usuário ("Login OK") sem emitir token/sessão, e nenhuma rota verifica identidade; o "dono" de um pedido é qualquer usuario_id enviado no body, e GET /pedidos/usuario/<id> lista pedidos de qualquer usuário. Severidade mantida em HIGH (caminho de autenticação já coberto pelos CRITICAL #1/#2).
Impact: Não há como distinguir admin de cliente nem impedir acesso a dados de terceiros (pedidos, usuários).
Recommendation: Login emitindo token assinado com SECRET_KEY e middleware de autenticação/autorização nas rotas (P-13).

### #13 [MEDIUM] Queries N+1 em listagens de pedidos e relatório (AP-13)
File: models.py:177-200, models.py:209-232, models.py:139-141, models.py:154-156, models.py:239-254
Description: get_pedidos_usuario e get_todos_pedidos fazem, para cada pedido, uma query de itens (cursor2) e, para cada item, uma query de produto (cursor3); criar_pedido consulta o mesmo produto duas vezes por item; relatorio_vendas faz 5 consultas separadas (COUNT/SUM por status) que caberiam em uma com GROUP BY/CASE.
Impact: Com P pedidos e I itens, 1 + P + P·I queries por requisição; degrada linearmente com o volume.
Recommendation: JOIN itens_pedido × produtos com WHERE pedido_id IN (...) e agregação única no relatório (P-08).

### #14 [MEDIUM] Validação de entrada ausente, incompleta e duplicada (AP-14)
File: controllers.py:169-170, controllers.py:239-240, controllers.py:43-50, controllers.py:72-90, controllers.py:153-158, controllers.py:195-201, models.py:139-146
Description: login e atualizar_status_pedido chamam dados.get(...) sem checar None (body vazio → AttributeError → 500); preco/estoque não têm tipo validado ("preco": "abc" → TypeError → 500); atualizar_produto não valida categoria nem tamanho do nome que criar_produto valida (regras copiadas pela metade); e-mail sem formato; itens do pedido não validam produto_id/quantidade (quantidade negativa gera total negativo e aumenta o estoque, models.py:146 e 164).
Impact: Erros 500 para entradas inválidas, dados inconsistentes gravados (categoria inválida via PUT, estoque inflado via quantidade negativa).
Recommendation: Validadores centralizados por recurso, reutilizados em create/update, respondendo 400 (P-10).

### #15 [MEDIUM] Error handling inconsistente com str(e) para o cliente (AP-15)
File: controllers.py:10-12, controllers.py:21-22, controllers.py:60-62, controllers.py:95-96, controllers.py:108-109, controllers.py:125-126, controllers.py:133-134, controllers.py:143-144, controllers.py:164-165, controllers.py:185-186, controllers.py:218-220, controllers.py:226-227, controllers.py:234-235, controllers.py:254-255, controllers.py:261-262, controllers.py:291-292, app.py:77-78, models.py:143, models.py:145
Description: Cada handler repete try/except Exception devolvendo {"erro": str(e)} com 500; não existe @app.errorhandler; criar_pedido no model sinaliza erro retornando {"erro": ...} em vez de lançar exceção de domínio.
Impact: Mensagens internas (SQL, caminhos) vazam ao cliente; formato de erro inconsistente; boilerplate em 17 lugares.
Recommendation: Exceções de domínio (NotFound, ValidationError) e handlers centrais que registram o erro e devolvem mensagem genérica no 500 (P-07).

### #16 [MEDIUM] Duplicação de mapeamento e de consultas (AP-18)
File: models.py:12-21, models.py:31-40, models.py:304-313, models.py:79-86, models.py:95-102, models.py:171-201, models.py:203-233, controllers.py:28-50, controllers.py:72-90
Description: O mapeamento row→dict de produto aparece 3 vezes e o de usuário 2 vezes; get_pedidos_usuario e get_todos_pedidos são idênticas exceto pelo WHERE; as validações de produto são copiadas entre criar_produto e atualizar_produto.
Impact: Correções precisam ser replicadas (ex.: remover senha em um lugar e esquecer o outro); divergência já existente entre create e update.
Recommendation: Funções únicas de serialização por entidade, consulta de pedidos parametrizada e validador compartilhado (P-12).

### #17 [LOW] Magic numbers e strings de regra de negócio (AP-19)
File: models.py:257-262, controllers.py:47-52, controllers.py:242, app.py:85, app.py:88, database.py:5, app.py:36, controllers.py:285
Description: Faixas de desconto 10000/5000/1000 e percentuais 0.1/0.05/0.02 inline; limites de nome 2/200 e lista de categorias no handler; lista de status no handler; porta 5000 e "loja.db" repetidos; versão "1.0.0" duplicada.
Impact: Regra de negócio difícil de localizar e alterar; valores divergem com o tempo.
Recommendation: Constantes nomeadas no domínio e valores de execução em config (P-12).

### #18 [LOW] print usado como log (AP-21)
File: controllers.py:8, controllers.py:11, controllers.py:57, controllers.py:61, controllers.py:106, controllers.py:161, controllers.py:179, controllers.py:182, controllers.py:208-210, controllers.py:219, controllers.py:248, controllers.py:250, app.py:56, app.py:83-86
Description: print("Login bem-sucedido: " + email), print("ENVIANDO EMAIL: ..."), print("!!! BANCO DE DADOS RESETADO !!!") etc.
Impact: Sem nível, timestamp ou destino configurável; e-mails de usuários em stdout.
Recommendation: Módulo logging com logger por módulo (P-15).

### #19 [LOW] Nomenclatura ruim (AP-20)
File: controllers.py:14, controllers.py:56, controllers.py:160, models.py:24, models.py:187, models.py:191, models.py:219, models.py:223
Description: Parâmetro/variável id sombreia o builtin id() (buscar_produto(id), id = models.criar_produto(...)); cursores numerados cursor2/cursor3; variável e genérica; mistura pt/en (health_check, get_todos_produtos).
Impact: Legibilidade e risco de bugs ao usar o builtin sombreado.
Recommendation: Nomes descritivos internos (produto_id, itens_cursor), mantendo o contrato externo (P-15).

### #20 [LOW] Imports não usados (AP-22)
File: models.py:2, database.py:2
Description: import sqlite3 em models.py e import os em database.py nunca são usados.
Impact: Ruído e dependências aparentes falsas.
Recommendation: Remover imports mortos (P-15).

================================
Total: 20 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| — | Nenhuma API deprecated encontrada para Python 3.x + Flask 3.1.1 + sqlite3 (stdlib) | — |

## Proposed MVC structure (preview da Fase 3)
```
code-smells-project/
├── app.py                  # entry point: create_app() + run (host/porta/debug da config)
├── config.py               # Config lida do ambiente (SECRET_KEY, DATABASE_PATH, PORT, DEBUG, CORS_ORIGINS, ADMIN_TOKEN)
├── .env.example
├── src/
│   ├── __init__.py         # create_app(): composition root (config, db, services, blueprints, handlers)
│   ├── database.py         # conexão por requisição (flask.g), schema, transação
│   ├── seed.py             # dados de exemplo com senha em hash
│   ├── errors.py           # exceções de domínio + handlers centrais
│   ├── auth.py             # emissão/verificação de token, decorators require_auth/require_admin
│   ├── models/             # acesso a dados parametrizado: produto, usuario, pedido, relatorio
│   ├── services/           # regra de negócio: produtos, usuarios, pedidos, relatorios, notificacoes
│   ├── validators/         # validação de payloads
│   ├── controllers/        # handlers finos por domínio
│   └── routes/             # blueprints com paths e métodos preservados
└── requirements.txt
```

Phase 2 complete. Report saved to ../reports/audit-project-1.md.
Proceed with refactoring (Phase 3)? [y/n]
