# Architecture Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express ^4.18.2 (sqlite3 ^5.1.6)
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-20

## Summary
CRITICAL: 6 | HIGH: 4 | MEDIUM: 6 | LOW: 4

## Findings

### #1 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: src/utils.js:2-5
Description: Objeto `config` com segredos literais no código: `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave live), `dbUser: "admin_master"`, `smtpUser: "no-reply@fullcycle.com.br"`.
Impact: Qualquer pessoa com acesso ao repositório obtém a chave do gateway de pagamento e a senha do banco de produção; rotação exige deploy.
Recommendation: Mover para `src/config/index.js` lendo `process.env` (com `.env.example` sem segredos reais) e remover os literais do código (P-01).

### #2 [CRITICAL] Exposição de dados de pagamento e segredo em log (AP-06)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` grava o número completo do cartão e a chave live do gateway na saída padrão a cada checkout. Severidade elevada de HIGH para CRITICAL por ser dado de pagamento + segredo de infraestrutura.
Impact: PAN de cartão e chave do gateway acabam em arquivos de log/agregadores (violação PCI-DSS, vazamento de credencial).
Recommendation: Remover o log; se necessário, logar apenas os 4 últimos dígitos via logger estruturado, sem a chave (P-06).

### #3 [CRITICAL] God Class (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` concentra conexão com o banco (`new sqlite3.Database(':memory:')`, linha 7), criação de schema e seed (`initDb`, linhas 10-23), definição de todas as rotas (`setupRoutes`, linhas 25-138), regra de pagamento/matrícula (linhas 43-64), relatório financeiro (linhas 80-129) e formatação de resposta.
Impact: Impossível testar ou evoluir qualquer parte isoladamente; toda mudança toca o mesmo arquivo; viola SRP e a separação MVC por completo.
Recommendation: Quebrar em `config/`, `database/` (connection + schema/seed), `models/` por entidade, `services/`, `controllers/` e `routes/` por domínio (P-03).

### #4 [CRITICAL] Endpoints administrativo e destrutivo sem autenticação (AP-04)
File: src/AppManager.js:80, src/AppManager.js:131-137
Description: `GET /api/admin/financial-report` expõe faturamento por curso e nomes/valores pagos de alunos publicamente; `DELETE /api/users/:id` apaga qualquer usuário sem nenhum middleware de auth.
Impact: Qualquer cliente anônimo lê dados financeiros e pessoais e apaga usuários arbitrários.
Recommendation: Proteger ambos com middleware `requireAdmin` (token `ADMIN_TOKEN` da config via `X-Admin-Token` / `Authorization: Bearer`; 401 sem token, 403 token errado) (P-13).

### #5 [CRITICAL] Armazenamento inseguro de senha (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto(pwd)` repete os 2 primeiros caracteres do base64 da senha e trunca em 10 chars — "hash" caseiro, reversível/colidível e sem salt (ex.: toda senha que começa com "se" gera o mesmo hash). Seed grava `pass = '123'` em texto puro (linha 18). Senha ausente vira default `"123456"` (linha 68).
Impact: Senhas triviais de recuperar e colisões massivas; vazamento do banco expõe credenciais dos usuários.
Recommendation: Serviço `passwordHasher` com `crypto.scrypt` (ou bcrypt) + salt aleatório; aplicar também ao seed; não inventar senha default (P-05).

### #6 [CRITICAL] Aprovação de pagamento falsa (AP-11)
File: src/AppManager.js:46
Description: `let status = cc.startsWith("4") ? "PAID" : "DENIED";` — a "cobrança" é decidida pelo primeiro dígito do cartão, sem gateway. Severidade elevada de HIGH para CRITICAL por estar no caminho de pagamento.
Impact: Qualquer número iniciado por "4" gera matrícula paga; a regra fica acoplada à rota e não pode ser trocada por um gateway real.
Recommendation: Extrair para `services/paymentGateway.js` (interface `charge({card, amount})`) injetado no serviço de checkout, mantendo a regra atual como implementação fake/sandbox (P-13, P-04).

### #7 [HIGH] Escrita multi-etapa sem transação / integridade quebrada (AP-10)
File: src/AppManager.js:50-61, src/AppManager.js:69-72, src/AppManager.js:133-135
Description: Checkout faz INSERT em `users` → `enrollments` → `payments` → `audit_logs` em callbacks independentes, sem `BEGIN/COMMIT/ROLLBACK`; falha no pagamento (linha 55) deixa matrícula sem pagamento. `DELETE FROM users WHERE id = ?` não trata `enrollments`/`payments` — a própria resposta admite: "as matrículas e pagamentos ficaram sujos no banco".
Impact: Dados parciais/órfãos; relatório financeiro passa a mostrar alunos "Unknown".
Recommendation: Envolver o checkout numa transação no serviço; no delete, remover payments → enrollments → user numa transação (ou FKs com ON DELETE CASCADE) (P-14).

### #8 [HIGH] Regra de negócio na camada de rota (Fat Controller) (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: O handler de `POST /api/checkout` (51 linhas) valida input, consulta curso e usuário, cria usuário com hash, decide pagamento, grava matrícula/pagamento/auditoria e formata resposta. O handler do relatório calcula receita (`courseData.revenue += payment.amount`) e monta o DTO dentro da rota.
Impact: Regra de domínio não reutilizável nem testável sem HTTP; qualquer mudança de regra mexe no roteamento.
Recommendation: Rotas finas → `checkoutController`/`reportController` → `checkoutService`/`reportService` → models (P-04).

### #9 [HIGH] Estado global mutável (AP-08)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:59
Description: `let globalCache = {}` e `let totalRevenue = 0` em escopo de módulo, exportados; `logAndCache` muta `globalCache` a cada checkout (`last_checkout_${userId}`) sem limite nem leitura.
Impact: Vazamento de memória crescente, estado compartilhado implícito entre requisições e difícil de testar; `totalRevenue` exportado por valor nunca reflete alterações.
Recommendation: Substituir por um serviço de cache injetado (instância criada no composition root) ou remover, já que nada lê o cache (P-16).

### #10 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:7, src/app.js:8-10
Description: O construtor de `AppManager` instancia o driver concreto (`new sqlite3.Database(':memory:')`); `app.js` cria o manager e ele registra rotas diretamente no `app`. Gateway, hasher e cache são funções importadas de `utils`.
Impact: Impossível substituir banco/gateway em testes; ordem de inicialização implícita (rotas antes do seed terminar).
Recommendation: Composition root em `src/app.js` (`createApp({ db })`) criando db → models → services → controllers → routers e injetando dependências (P-04).

### #11 [MEDIUM] Queries N+1 no relatório financeiro (AP-13)
File: src/AppManager.js:83, src/AppManager.js:89-92, src/AppManager.js:102-106
Description: Para cada curso, `SELECT * FROM enrollments WHERE course_id = ?`; para cada matrícula, `SELECT ... FROM users WHERE id = ?` e `SELECT ... FROM payments WHERE enrollment_id = ?` — 1 + C + 2·E consultas.
Impact: Latência e carga crescem linearmente com matrículas; ordem dos cursos/alunos no JSON depende do tempo de resposta dos callbacks.
Recommendation: Uma única query com `LEFT JOIN` courses/enrollments/users/payments, agregada no service, preservando o shape `{course, revenue, students:[{student, paid}]}` (P-08).

### #12 [MEDIUM] Callback hell e sincronização manual (AP-17)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128, src/AppManager.js:86-98, src/AppManager.js:117-121
Description: Até 5 níveis de callbacks aninhados no checkout (`db.get → db.get → db.run → db.run → db.run`) e no relatório; `const self = this` para escapar de `function(){}`; contadores `coursesPending--`/`enrPending--` com a lógica de finalização duplicada (linhas 96-98 e 119-121).
Impact: Fluxo difícil de seguir, erros facilmente engolidos, propenso a respostas duplas/ausentes.
Recommendation: Wrapper Promise (`run/get/all`) sobre o sqlite3 e `async/await` em toda a cadeia (P-09).

### #13 [MEDIUM] Error handling inconsistente (AP-15)
File: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-135
Description: Erros ignorados: `audit_logs` (linha 57), enrollments (linha 92-93 — com `err`, `enrollments.length` lança TypeError e derruba o processo), users/payments (104-106) e o DELETE (133, responde sucesso mesmo com erro). Erro de banco em curso vira 404 (linha 38). Respostas de erro em texto puro, sem handler central `(err, req, res, next)`.
Impact: Crash do processo em erro de banco, falhas silenciosas e mensagens enganosas.
Recommendation: Erros de domínio (`NotFoundError`, `ValidationError`, `PaymentDeclinedError`) + middleware de erro central mantendo o formato texto atual (P-07).

### #14 [MEDIUM] Validação de entrada incompleta (AP-14)
File: src/AppManager.js:35, src/AppManager.js:46, src/AppManager.js:68
Description: `pwd` não é obrigatório (vira `"123456"`); tipos não validados — `card` numérico faz `cc.startsWith` lançar TypeError dentro de callback e derrubar o servidor; `eml` sem validação de formato; `c_id` sem checagem de inteiro. `req.params.id` do DELETE não validado.
Impact: Um único request malformado derruba a API (DoS); dados inválidos gravados.
Recommendation: Validador do payload de checkout no controller (strings obrigatórias, `card` string, `c_id` inteiro), preservando `400 "Bad Request"` (P-10).

### #15 [MEDIUM] Uso de API obsoleta só de callback (AP-16)
File: src/AppManager.js:1, src/AppManager.js:37, src/AppManager.js:40, src/AppManager.js:50, src/AppManager.js:54, src/AppManager.js:57, src/AppManager.js:69, src/AppManager.js:83, src/AppManager.js:92, src/AppManager.js:104, src/AppManager.js:106, src/AppManager.js:133
Description: Todo o acesso a dados usa a API de callbacks do `sqlite3` (`db.get/all/run(sql, params, cb)`) e `sqlite3.verbose()` (modo de depuração) em código de aplicação.
Impact: Impede `async/await`, alimenta o callback hell (#12) e o tratamento de erro inconsistente (#13).
Recommendation: Wrapper com `util.promisify`/Promise em `database/connection.js`; remover `.verbose()` fora de dev (P-11).

### #16 [MEDIUM] Configuração de execução fixa (AP-12)
File: src/utils.js:6, src/app.js:12
Description: `port: 3000` fixo no objeto `config`, sem leitura de `process.env.PORT`; banco `':memory:'` fixo (AppManager.js:7). Severidade reduzida de HIGH para MEDIUM: não há debug/CORS aberto, apenas falta de configuração por ambiente.
Impact: Impossível mudar porta/banco por ambiente sem editar código.
Recommendation: `config.port = Number(process.env.PORT) || 3000`, `config.dbPath = process.env.DB_PATH || ':memory:'` (P-01).

### #17 [LOW] Nomenclatura ruim (AP-20)
File: src/AppManager.js:29-33, src/AppManager.js:4, src/utils.js:17, src/utils.js:1, src/app.js:13
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`; nomes enganosos `badCrypto`, `AppManager`, `utils` que guarda configuração; log "Frankenstein LMS". Campos externos `usr`, `eml`, `pwd`, `c_id`, `card` são contrato e devem ser preservados.
Impact: Leitura e manutenção mais difíceis.
Recommendation: Renomear internamente (`name`, `email`, `password`, `courseId`, `cardNumber`) mantendo os campos do request (P-15).

### #18 [LOW] Magic numbers / strings (AP-19)
File: src/AppManager.js:21, src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:6, src/utils.js:19
Description: Status `'PAID'`/`'DENIED'` repetidos como literais; prefixo `"4"` de aprovação; senha default `"123456"`; porta `3000`; `10000` iterações do "hash".
Impact: Regras implícitas espalhadas; risco de divergência ao alterar.
Recommendation: Constantes (`PAYMENT_STATUS.PAID/DENIED`) e config (P-12).

### #19 [LOW] console.log como log (AP-21)
File: src/app.js:13, src/utils.js:13, src/AppManager.js:45
Description: `console.log` usado para boot, "cache" e processamento de cartão.
Impact: Sem níveis/estrutura; contribuiu para o vazamento do #2.
Recommendation: Logger mínimo centralizado (níveis) e remoção dos logs de debug (P-15).

### #20 [LOW] Imports não usados / código morto (AP-22)
File: src/AppManager.js:2, src/utils.js:2-5, src/utils.js:10, src/utils.js:25
Description: `totalRevenue` importado em AppManager.js:2 e nunca usado; `globalCache` exportado sem consumidor; `config.dbUser`, `config.dbPass`, `config.smtpUser` nunca lidos.
Impact: Ruído e falsa impressão de funcionalidade (ex.: SMTP inexistente).
Recommendation: Remover o que não é usado (P-15).

================================
Total: 20 findings
================================
```

Sem ocorrências de SQL Injection (AP-02): todas as queries usam placeholders `?`.

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| src/AppManager.js:37, 40, 50, 54, 57, 69, 83, 92, 104, 106, 133 | `sqlite3` API só de callbacks (`db.get/all/run(..., cb)`) | Wrapper Promise / `util.promisify` + `async/await` |
| src/AppManager.js:1 | `sqlite3.verbose()` em código de produção | `require('sqlite3')` sem verbose (verbose só em dev) |

Nenhuma outra API deprecated encontrada para Node.js + Express 4 (`new Buffer`, `url.parse`, `req.param()`, `body-parser`, `var` não ocorrem).

## Proposed MVC structure (preview da Fase 3)
```
ecommerce-api-legacy/
├── package.json                  # main/start → src/server.js
├── .env.example                  # PORT, DB_PATH, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY
└── src/
    ├── server.js                 # entry point: createApp() + listen(config.port)
    ├── app.js                    # composition root (db → models → services → controllers → routes)
    ├── config/index.js           # process.env
    ├── database/
    │   ├── connection.js         # sqlite3 + wrapper Promise (run/get/all/transaction)
    │   └── schema.js             # CREATE TABLE + seed
    ├── models/                   # userModel, courseModel, enrollmentModel, paymentModel, auditLogModel
    ├── services/                 # checkoutService, reportService, userService, paymentGateway, passwordHasher
    ├── controllers/              # checkoutController, reportController, userController
    ├── routes/                   # checkoutRoutes, adminRoutes, userRoutes
    ├── middlewares/              # errorHandler, auth (requireAdmin), asyncHandler
    └── errors.js                 # NotFoundError, ValidationError, PaymentDeclinedError
```

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
