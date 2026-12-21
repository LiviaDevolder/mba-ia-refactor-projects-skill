# Architecture Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.18.2
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-20

## Summary
CRITICAL: 5 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] God Class AppManager (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` abre a conexão (`new sqlite3.Database(':memory:')`, linha 7), cria o schema e faz o seed (`initDb()`, linhas 10-23), define todas as rotas (`setupRoutes(app)`, linhas 25-138) e contém a regra de negócio de checkout, pagamento, relatório financeiro e exclusão de usuários, com SQL inline de 5 tabelas.
Impact: Nenhuma camada pode ser testada ou alterada isoladamente; qualquer mudança em pagamento, relatório ou schema mexe no mesmo arquivo; impossível trocar o banco ou o gateway.
Recommendation: Quebrar por responsabilidade e domínio: config, database (connection + schema/seed), models por entidade, controllers por domínio, services (pagamento, hash, cache), routes e composition root (P-03).

### #2 [CRITICAL] Credenciais e chave de gateway hardcoded (AP-01)
File: src/utils.js:2-5
Description: Objeto `config` com `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave de produção) e `smtpUser` literais no código.
Impact: Qualquer pessoa com acesso ao repositório obtém a senha do banco e a chave live do gateway de pagamento; rotação exige deploy.
Recommendation: Mover para variáveis de ambiente lidas em `config/index.js`, documentar em `.env.example` sem valores reais (P-01).

### #3 [CRITICAL] Armazenamento inseguro de senha (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto(pwd)` é um "hash" caseiro que concatena os 2 primeiros caracteres do base64 da senha e trunca em 10 chars (sem salt, reversível/colidível); o seed grava a senha `'123'` em texto puro (linha 18); no checkout, senha ausente vira o default fixo `"123456"` (linha 68).
Impact: Vazamento do banco expõe as senhas; senhas diferentes com mesmo prefixo colidem; usuários criados sem senha compartilham uma senha conhecida.
Recommendation: Hash forte com salt (`crypto.scrypt` + `timingSafeEqual`) num `services/passwordHasher.js`; seed grava hash da mesma senha de exemplo (P-05).

### #4 [CRITICAL] Endpoints administrativo e destrutivo sem autenticação (AP-04)
File: src/AppManager.js:80, src/AppManager.js:131
Description: `GET /api/admin/financial-report` (receita e alunos por curso) e `DELETE /api/users/:id` estão registrados sem nenhum middleware de autenticação/autorização.
Impact: Qualquer cliente anônimo lê dados financeiros e nomes de alunos, e apaga qualquer usuário.
Recommendation: Middleware `requireAdmin` com `ADMIN_TOKEN` da config (header `X-Admin-Token` / `Authorization: Bearer`), 401 sem token e 403 com token errado (P-13).

### #5 [CRITICAL] Número do cartão e chave do gateway escritos em log (AP-06)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` registra o PAN completo e a chave live do gateway. Severidade elevada de HIGH para CRITICAL por ser dado de pagamento e segredo de infraestrutura.
Impact: Logs passam a conter dados de cartão (violação PCI-DSS) e o segredo do gateway.
Recommendation: Remover o log; se necessário, registrar só os últimos 4 dígitos via logger, nunca a chave (P-06).

### #6 [HIGH] Escrita multi-etapa sem transação e exclusão que deixa órfãos (AP-10)
File: src/AppManager.js:50-63, src/AppManager.js:69-71, src/AppManager.js:131-137
Description: O checkout faz `INSERT INTO users`, `INSERT INTO enrollments`, `INSERT INTO payments` e `INSERT INTO audit_logs` em callbacks separados, sem `BEGIN/COMMIT/ROLLBACK`; falha no pagamento deixa matrícula sem pagamento. `DELETE FROM users WHERE id = ?` não remove matrículas/pagamentos — a própria resposta admite "as matrículas e pagamentos ficaram sujos no banco".
Impact: Dados inconsistentes (matrículas sem pagamento, pagamentos órfãos) que distorcem o relatório financeiro.
Recommendation: Executar o checkout numa transação e excluir em cascata (payments → enrollments → user) dentro de transação (P-14).

### #7 [HIGH] Aprovação de pagamento por regra trivial no código de produção (AP-11)
File: src/AppManager.js:46
Description: `let status = cc.startsWith("4") ? "PAID" : "DENIED";` decide o pagamento pelo primeiro dígito do cartão, dentro da rota, sem gateway abstraído. Caminho de pagamento.
Impact: Qualquer cartão começando com 4 é aprovado; não há como plugar um gateway real sem reescrever a rota.
Recommendation: Extrair para `services/paymentGateway.js` com interface `charge({ card, amount })`, injetado no controller; a regra simulada fica isolada e documentada (P-04).

### #8 [HIGH] Regra de negócio nas rotas (Fat Controller) (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: O handler de `POST /api/checkout` (51 linhas) valida, busca curso, cria usuário, faz hash, decide pagamento, matricula, grava pagamento e auditoria; o de `GET /api/admin/financial-report` (50 linhas) consulta 4 tabelas e calcula receita, tudo com `db.run/get/all` direto na rota.
Impact: Regras de checkout e de receita não são reutilizáveis nem testáveis sem HTTP.
Recommendation: Rotas finas que chamam `CheckoutController`/`ReportController`; SQL nos models (P-04).

### #9 [HIGH] Estado global mutável exportado (AP-08)
File: src/utils.js:9-15, src/utils.js:25
Description: `let globalCache = {}` mutado por `logAndCache` a cada checkout e `let totalRevenue = 0`, ambos exportados no módulo.
Impact: Cache cresce sem limite por usuário (vazamento de memória), compartilhado entre requisições e impossível de isolar em testes.
Recommendation: Substituir por um serviço de cache instanciado na composition root e injetado no controller (P-16).

### #10 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:1-2, src/AppManager.js:7, src/app.js:8-10
Description: O construtor de `AppManager` instancia o driver concreto (`new sqlite3.Database(':memory:')`) e importa `config`, `logAndCache` e `badCrypto` diretamente de `utils`; `app.js` depende de `manager.initDb()` + `manager.setupRoutes(app)`.
Impact: Impossível substituir banco, hash ou cache em testes sem monkeypatch.
Recommendation: Composition root (`createApp`) cria conexão, models, services e controllers e injeta via construtor (P-04).

### #11 [HIGH] Porta fixa no código sem leitura de ambiente (AP-12)
File: src/utils.js:6, src/app.js:12
Description: `port: 3000` literal no objeto de config, usado em `app.listen(config.port, ...)`; não há leitura de `process.env.PORT`.
Impact: Não é possível subir em outra porta/ambiente sem alterar código; conflita com outros serviços.
Recommendation: `config/index.js` lê `PORT` (default 3000) e demais variáveis do ambiente (P-01).

### #12 [MEDIUM] Queries N+1 no relatório financeiro (AP-13)
File: src/AppManager.js:83, src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106
Description: Para cada curso (`SELECT * FROM courses`) roda `SELECT * FROM enrollments WHERE course_id = ?` e, para cada matrícula, `SELECT ... FROM users` e `SELECT ... FROM payments` — 1 + C + 2·M consultas.
Impact: Latência cresce linearmente com matrículas; relatório lento com dados reais.
Recommendation: Uma consulta com `LEFT JOIN` courses/enrollments/users/payments e agregação em memória no model/controller (P-08).

### #13 [MEDIUM] Callback hell e contadores manuais de pendência (AP-17)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128
Description: Até 6 níveis de callbacks aninhados no checkout (`db.get → db.get → db.run → db.run → db.run`) e 5 no relatório; `const self = this` (linha 26) para escapar de `function(err)`; contadores `coursesPending`/`enrPending` (linhas 86, 93, 97, 117, 120) para saber quando responder.
Impact: Fluxo difícil de ler e de tratar erros; ordem dos alunos no relatório não determinística.
Recommendation: Wrapper Promise sobre o sqlite3 e `async/await` em toda a cadeia (P-09).

### #14 [MEDIUM] Error handling inconsistente e erros ignorados (AP-15)
File: src/AppManager.js:57, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-135, src/app.js:5-10
Description: Callbacks ignoram `err` (`(err, enrollments) => { let enrPending = enrollments.length` quebra se houver erro; `DELETE` responde sucesso mesmo com erro; erro do audit log ignorado); erros como texto puro (`"Erro DB"`) e sucessos em JSON; nenhum middleware `(err, req, res, next)` central — exceções dentro de callbacks do sqlite derrubam o processo.
Impact: Erros silenciosos, respostas incoerentes e possibilidade de crash do servidor.
Recommendation: Exceções de domínio + `asyncHandler` + error handler central preservando as mensagens texto existentes (P-07).

### #15 [MEDIUM] Validação de entrada incompleta (AP-14)
File: src/AppManager.js:35, src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:132-133
Description: Só checa presença de `usr`, `eml`, `c_id`, `card`; `pwd` é opcional (cai no default `"123456"`); `card` não é validado como string (`cc.startsWith` com número lança `TypeError` dentro do callback → crash); e-mail sem validação de formato; `:id` do DELETE não validado e exclusão de id inexistente responde sucesso.
Impact: Entradas inválidas derrubam o processo ou criam dados inconsistentes.
Recommendation: Validator do checkout (tipos e formato) no controller, retornando 400 com a mensagem existente "Bad Request" (P-10).

### #16 [MEDIUM] API de callbacks do sqlite3 em vez de async/await (AP-16)
File: src/AppManager.js:37, src/AppManager.js:40, src/AppManager.js:50, src/AppManager.js:54, src/AppManager.js:57, src/AppManager.js:83, src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133
Description: Uso exclusivo da API só-callback do `sqlite3` (`db.get/run/all(sql, params, cb)`) em Node.js 22, onde o idioma moderno é Promise/`async-await`.
Impact: Impede tratamento de erro com `try/catch`, alimenta o callback hell (#13).
Recommendation: Wrapper `util.promisify`/Promise em `database/connection.js` (P-11).

### #17 [LOW] Magic numbers e strings de regra de negócio (AP-19)
File: src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:19
Description: Prefixo de aprovação `"4"`, status `"PAID"`/`"DENIED"` repetidos, senha default `"123456"`, laço de `10000` iterações no hash.
Impact: Regras escondidas e duplicadas, fáceis de divergir.
Recommendation: Constantes nomeadas (`PAYMENT_STATUS`, `APPROVED_CARD_PREFIX`) (P-12).

### #18 [LOW] Nomenclatura ruim e enganosa (AP-20)
File: src/AppManager.js:4, src/AppManager.js:29-33, src/utils.js:1, src/utils.js:17, src/app.js:13
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`; classe genérica `AppManager`; módulo `utils` que guarda configuração; função `badCrypto`; log "Frankenstein LMS".
Impact: Código difícil de ler e entender a intenção.
Recommendation: Nomes descritivos internos (`name`, `email`, `password`, `courseId`, `cardNumber`), preservando os campos externos `usr/eml/pwd/c_id/card` (P-15).

### #19 [LOW] console.log como mecanismo de log (AP-21)
File: src/app.js:13, src/utils.js:13
Description: `console.log` para boot e para "[LOG] Salvando no cache" a cada checkout (o log do cartão em AppManager.js:45 está no #5).
Impact: Sem níveis, sem como silenciar em teste/produção.
Recommendation: Logger mínimo centralizado com níveis (P-15).

### #20 [LOW] Código morto e imports não usados (AP-22)
File: src/AppManager.js:2, src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25
Description: `totalRevenue` exportado e importado mas nunca usado; `dbUser`, `dbPass`, `smtpUser` nunca lidos; `globalCache` só escrito, nunca lido.
Impact: Ruído e falsa impressão de funcionalidades existentes.
Recommendation: Remover (P-15).

================================
Total: 20 findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| src/AppManager.js:37, 40, 50, 54, 57, 83, 92, 104, 106, 133 | Nenhuma API formalmente deprecated. Idioma antigo: API só-callback do `sqlite3` (`db.get/run/all` com callback aninhado) | Wrapper Promise (`util.promisify`) + `async/await` |

## Errata (code review posterior à execução)
A tabela "Deprecated APIs" passou a dizer que callbacks do `sqlite3` são um idioma antigo, não uma API deprecated.

## Proposed MVC structure (preview da Fase 3)
```
src/
├── server.js                  # entry point: createApp() + listen(config.port)
├── app.js                     # composition root: db, models, services, controllers, routes
├── config/index.js            # process.env (PORT, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY...)
├── database/
│   ├── connection.js          # sqlite3 :memory: + wrapper Promise + transaction()
│   └── schema.js              # CREATE TABLE + seed
├── models/                    # userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, reportModel
├── controllers/               # checkoutController, reportController, userController
├── services/                  # paymentGateway, passwordHasher, cache, logger
├── routes/                    # checkoutRoutes, adminRoutes, userRoutes
└── middlewares/               # errorHandler, auth (requireAdmin), asyncHandler
```

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
