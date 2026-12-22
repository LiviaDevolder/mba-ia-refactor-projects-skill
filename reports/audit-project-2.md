# Architecture Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   Node.js (v22) + Express 4.18.2 (sqlite3 5.1.6)
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 5 | MEDIUM: 5 | LOW: 4

## Findings

### #1 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: src/utils.js:2-5, src/AppManager.js:45
Description: O objeto `config` em `utils.js` guarda segredos literais: `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave de produção `pk_live_`), além de `dbUser: "admin_master"` e `smtpUser`. A chave do gateway é usada em `AppManager.js:45`. Nada é lido de `process.env`.
Impact: Qualquer pessoa com acesso ao repositório obtém a senha do banco e a chave live do gateway de pagamento; rotacionar exige alterar código e fazer deploy.
Recommendation: Mover toda configuração para `src/config/index.js` lendo `process.env` (com `.env.example` sem segredos reais) e remover os literais (P-01).

### #2 [CRITICAL] Endpoints administrativo e destrutivo sem autenticação (AP-04)
File: src/AppManager.js:80-129, src/AppManager.js:131-137
Description: `GET /api/admin/financial-report` devolve receita por curso e nome de cada aluno com o valor pago, sem nenhum middleware de auth. `DELETE /api/users/:id` apaga qualquer usuário pelo id, também sem autenticação.
Impact: Qualquer cliente anônimo lê dados financeiros e pessoais de todos os alunos e apaga contas arbitrárias.
Recommendation: Proteger as duas rotas com middleware `requireAdmin` (token `ADMIN_TOKEN` da config; 401 sem token, 403 com token errado) (P-13).

### #3 [CRITICAL] Número de cartão e chave do gateway gravados em log (AP-06)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` escreve o número completo do cartão (`req.body.card`) e a chave live do gateway na saída padrão. Severidade elevada de HIGH para CRITICAL por envolver dado de pagamento e segredo de infraestrutura (regra do catálogo).
Impact: Logs passam a conter PAN completo e a chave do gateway: violação de PCI-DSS e vazamento para qualquer sistema/pessoa com acesso aos logs.
Recommendation: Remover o log; se for necessário rastrear, registrar só os 4 últimos dígitos mascarados e nunca a chave, via logger estruturado (P-06).

### #4 [CRITICAL] Armazenamento inseguro de senha (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68-69
Description: `badCrypto(pwd)` é um "hash" caseiro: repete os 2 primeiros caracteres do base64 da senha e corta em 10 chars, sem salt (senhas com o mesmo prefixo geram o mesmo valor e é reversível na prática). O seed grava a senha em texto puro (`'123'`). No checkout, quando `pwd` não é enviado, o usuário é criado com a senha padrão `"123456"`. Está no caminho de criação de conta + pagamento.
Impact: Vazamento do banco expõe as senhas imediatamente; colisões triviais (ex.: qualquer senha começando com os mesmos 2 caracteres produz o mesmo valor); contas criadas com senha padrão conhecida.
Recommendation: Substituir por `crypto.scrypt` com salt aleatório (serviço `passwordHasher`), gravar o seed já com hash da mesma senha de exemplo e não usar senha padrão (P-05).

### #5 [CRITICAL] God Class AppManager (AP-03)
File: src/AppManager.js:4-139
Description: A classe `AppManager` cria a conexão (`new sqlite3.Database(':memory:')`, linha 7), cria o schema e faz seed (`initDb`, linhas 10-23), registra todas as rotas (`setupRoutes(app)`, linhas 25-138) e contém regra de pagamento, matrícula, relatório financeiro e exclusão de usuário com SQL inline — 4 domínios (usuários, cursos, matrículas/pagamentos, auditoria) num único arquivo.
Impact: Nenhuma parte pode ser testada ou alterada isoladamente; qualquer mudança em uma rota arrisca as outras; impossível trocar banco ou gateway.
Recommendation: Quebrar por responsabilidade e domínio: `database/` (conexão + schema/seed), `models/` (repositórios), `services/`, `controllers/`, `routes/`, `config/` e composition root em `app.js` (P-03).

### #6 [HIGH] Pagamento aprovado por regra trivial e checkout em nome de usuário existente sem verificação (AP-11)
File: src/AppManager.js:40, src/AppManager.js:46, src/AppManager.js:73-75
Description: O "gateway" é `let status = cc.startsWith("4") ? "PAID" : "DENIED"` — qualquer string começando com "4" é aprovada. Além disso, se o e-mail (`eml`) já existe, o checkout segue com `user.id` sem conferir `pwd` (linhas 73-75), ou seja, qualquer um matricula/cobra em nome de outro usuário só sabendo o e-mail. Severidade mantida em HIGH (caminho de pagamento já considerado).
Impact: Matrículas "pagas" sem cobrança real; um cliente consegue criar matrículas e pagamentos associados à conta de terceiros.
Recommendation: Abstrair o gateway num serviço injetado (`paymentGateway`) que só simula aprovação com configuração explícita de desenvolvimento e falha fechada sem ela; exigir que `pwd` confira com o hash ao reutilizar um usuário existente (P-13).

### #7 [HIGH] Escrita multi-etapa sem transação e exclusão que deixa órfãos (AP-10)
File: src/AppManager.js:14-15, src/AppManager.js:50-61, src/AppManager.js:69-71, src/AppManager.js:133-135
Description: O checkout faz `INSERT INTO users` → `INSERT INTO enrollments` → `INSERT INTO payments` → `INSERT INTO audit_logs` em callbacks separados, sem `BEGIN/COMMIT/ROLLBACK`; uma falha no meio deixa usuário/matrícula sem pagamento. `enrollments.user_id/course_id` e `payments.enrollment_id` não têm FK declarada, e `DELETE FROM users WHERE id = ?` não trata matrículas nem pagamentos — a própria resposta admite: "as matrículas e pagamentos ficaram sujos no banco".
Impact: Dados inconsistentes (matrícula sem pagamento, pagamentos de usuários inexistentes); o relatório financeiro passa a listar alunos "Unknown" com receita de usuários apagados.
Recommendation: Envolver o checkout numa transação com rollback; declarar FKs (`PRAGMA foreign_keys = ON`) e apagar/tratar matrículas e pagamentos do usuário na mesma transação do DELETE (P-14).

### #8 [HIGH] Regra de negócio e SQL dentro dos handlers HTTP (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: O handler de `POST /api/checkout` (50 linhas) faz validação, busca de curso, busca/criação de usuário, hash de senha, decisão de pagamento, matrícula, auditoria e cache. O handler do relatório (50 linhas) consulta 4 tabelas e calcula receita (`courseData.revenue += payment.amount` quando `status === 'PAID'`) dentro da rota.
Impact: Regras de pagamento e relatório não são reutilizáveis nem testáveis sem subir HTTP e banco.
Recommendation: Mover a regra para services/controllers (`checkoutService`, `reportService`) e o SQL para models; rotas só mapeiam request → controller (P-04).

### #9 [HIGH] Estado global mutável em módulo (AP-08)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:2
Description: `let globalCache = {}` é mutado por `logAndCache` (linha 14) a cada checkout (`last_checkout_${userId}`) e exportado; `let totalRevenue = 0` é exportado e importado em `AppManager.js:2`. Como `totalRevenue` é primitivo, o valor importado é uma cópia que nunca reflete mudanças.
Impact: Cache cresce sem limite e é compartilhado por todo o processo; estado escondido entre módulos dificulta testes e gera bugs silenciosos.
Recommendation: Substituir por um serviço de cache instanciado na composition root e injetado onde for usado; remover `totalRevenue` (P-16).

### #10 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:2, src/AppManager.js:7, src/app.js:8-10
Description: O construtor instancia a dependência concreta `new sqlite3.Database(':memory:')`; a classe importa `config`, `badCrypto` e `logAndCache` diretamente de `utils`; `app.js` cria o `AppManager` e chama `initDb()`/`setupRoutes(app)` sem nenhuma injeção.
Impact: Impossível substituir banco, hasher ou gateway em testes sem monkeypatch; toda mudança de infraestrutura exige editar a classe de negócio.
Recommendation: Composition root em `src/app.js` que cria a conexão, os repositórios e os serviços e os injeta nos controllers/rotas (P-04).

### #11 [MEDIUM] Error handling inconsistente e erros ignorados (AP-15)
File: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-135
Description: Callbacks ignoram `err`: o insert de `audit_logs` (57) segue mesmo com erro; no relatório, `enrollments.length` (93) é lido sem checar `err`, o que lança `TypeError` não capturado e derruba o processo se a query falhar; `db.get` de users/payments (104-106) ignora `err`; o DELETE (133-135) ignora `err` e responde 200 mesmo para id inexistente. Na linha 38, erro de banco vira 404 "Curso não encontrado". Respostas de erro são texto puro e as de sucesso JSON; não há middleware `(err, req, res, next)` central.
Impact: Falhas mascaradas como sucesso ou 404, possível queda do processo e respostas de erro sem padrão.
Recommendation: Wrapper Promise no driver + `asyncHandler` nas rotas + `errorHandler` central que loga o detalhe e devolve mensagem genérica no formato atual (texto) (P-07).

### #12 [MEDIUM] Validação de entrada incompleta (AP-14)
File: src/AppManager.js:35, src/AppManager.js:68, src/AppManager.js:132
Description: O checkout só testa presença de `usr`, `eml`, `c_id` e `card`; `pwd` é opcional (cai no default `"123456"`), não há validação de formato de e-mail, de tipo de `c_id` nem de formato do cartão (`cc.startsWith` quebra com 500 se `card` for número). O mesmo usuário pode se matricular várias vezes no mesmo curso. `req.params.id` do DELETE não é validado.
Impact: Dados incoerentes gravados (e-mails inválidos, matrículas duplicadas) e 500 para entradas de tipo errado.
Recommendation: Validador dedicado para o payload de checkout (tipos e formatos) e para o id do DELETE, retornando 400 com mensagem (P-10).

### #13 [MEDIUM] Queries N+1 no relatório financeiro (AP-13)
File: src/AppManager.js:83, src/AppManager.js:89-106
Description: Para cada curso (`courses.forEach`, 89) roda `SELECT * FROM enrollments WHERE course_id = ?` (92) e, para cada matrícula (`enrollments.forEach`, 102), mais dois `db.get` — users (104) e payments (106). São 1 + C + 2·E queries.
Impact: O tempo do relatório cresce linearmente com o número de matrículas; com volume real o endpoint fica lento e sobrecarrega o banco.
Recommendation: Uma única query com `LEFT JOIN` courses → enrollments → users → payments, agregando no service (P-08).

### #14 [MEDIUM] Callback hell com contadores manuais (AP-17)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128
Description: O checkout tem 6 níveis de callbacks aninhados (`db.get` → `db.get` → `db.run` → `db.run` → `db.run`) e usa `const self = this` (26) para escapar do `function(err)`; o relatório sincroniza callbacks com `coursesPending--`/`enrPending--` e `if (... === 0) res.json(report)` duplicado (96-98 e 118-121). A ordem de `report` depende da ordem de chegada dos callbacks.
Impact: Fluxo difícil de ler e de tratar erros; risco de resposta dupla ou nunca enviada; ordem do relatório não determinística.
Recommendation: Wrapper Promise (`run/get/all`) e `async/await` em toda a cadeia (P-09).

### #15 [MEDIUM] Porta fixa sem leitura de ambiente (AP-12)
File: src/utils.js:6, src/app.js:12
Description: `port: 3000` é literal no objeto `config` e usado em `app.listen(config.port)`; não há `process.env.PORT`. Severidade reduzida de HIGH para MEDIUM: não há debug, CORS aberto nem bind fixo — só a porta é inflexível, sem impacto de segurança.
Impact: Impossível subir a aplicação em outra porta (conflito local, container, PaaS) sem alterar código.
Recommendation: Ler `PORT` do ambiente em `config/index.js` com default 3000 (P-01).

### #16 [LOW] Magic numbers / strings de regra de negócio (AP-19)
File: src/AppManager.js:21, src/AppManager.js:46, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:19
Description: Status `'PAID'`/`'DENIED'` repetidos como literais (21, 46, 108), prefixo de aprovação `"4"` (46), senha padrão `"123456"` (68) e o loop `10000` do hash (19).
Impact: Regras espalhadas e fáceis de divergir entre arquivos.
Recommendation: Constantes nomeadas (`PAYMENT_STATUS.PAID` etc.) em um módulo de domínio (P-12).

### #17 [LOW] Nomenclatura ruim e enganosa (AP-20)
File: src/AppManager.js:4, src/AppManager.js:29-33, src/utils.js:1, src/utils.js:17, src/app.js:13
Description: Variáveis `u`, `e`, `p`, `cid`, `cc` (29-33); classe genérica `AppManager`; `utils.js` guarda configuração; função `badCrypto`; mensagem "Frankenstein LMS". Campos do request (`usr`, `eml`, `pwd`, `c_id`, `card`) devem ser mantidos no contrato.
Impact: Código difícil de ler e de entender a intenção.
Recommendation: Renomear internamente (`name`, `email`, `password`, `courseId`, `cardNumber`), preservando os campos da API (P-15).

### #18 [LOW] console.log como mecanismo de log (AP-21)
File: src/app.js:13, src/utils.js:13
Description: `console.log` usado para log de boot e `[LOG] Salvando no cache` a cada checkout (o log do cartão em `AppManager.js:45` é tratado no #3).
Impact: Sem níveis nem formato; impossível filtrar/desligar em produção.
Recommendation: Logger mínimo com níveis (`services/logger.js`) usado no lugar de `console.log` (P-15).

### #19 [LOW] Código morto e exports não usados (AP-22)
File: src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25, src/AppManager.js:2
Description: `totalRevenue` é exportado e importado em `AppManager.js:2` mas nunca usado; `globalCache` é exportado e nunca lido fora do módulo; `dbUser`, `dbPass` e `smtpUser` nunca são usados (o banco é `:memory:` sem credencial). A tabela `audit_logs` só é escrita, nunca lida.
Impact: Ruído que sugere funcionalidades inexistentes e mantém segredos sem necessidade.
Recommendation: Remover exports e configurações sem uso (P-15).

================================
Total: 19 findings
================================
```

## Deprecated APIs
Nenhuma API deprecated encontrada para Node.js 22 / Express 4.18. Observações (idiomas antigos, não deprecated):

| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| src/AppManager.js:37-135 | (idioma antigo, não deprecated) API só de callback do `sqlite3` | Wrapper Promise / `async-await` (ver #14) |
| src/AppManager.js:29-33, src/AppManager.js:46, src/AppManager.js:81 | (idioma antigo, não deprecated) `let` para valores nunca reatribuídos | `const` |

## Proposed MVC structure (preview da Fase 3)
```
ecommerce-api-legacy/
├── package.json                 # start → node src/server.js
├── .env.example                 # PORT, ADMIN_TOKEN, PAYMENT_GATEWAY_KEY, PAYMENT_SIMULATION...
└── src/
    ├── server.js                # entry point: createApp() + listen(config.port)
    ├── app.js                   # composition root (db, models, services, controllers, routes)
    ├── config/index.js          # process.env
    ├── database/
    │   ├── connection.js        # sqlite :memory: + wrapper Promise + transação
    │   └── schema.js            # CREATE TABLE (com FKs) + seed (senha com hash)
    ├── models/                  # userModel, courseModel, enrollmentModel, paymentModel, auditLogModel
    ├── services/                # checkoutService, reportService, paymentGateway, passwordHasher, cache, logger
    ├── controllers/             # checkoutController, adminController, userController
    ├── routes/                  # checkoutRoutes, adminRoutes, userRoutes (express.Router)
    └── middlewares/             # auth (requireAdmin), errorHandler, asyncHandler, validation
```

Phase 2 complete. Report saved to ../reports/audit-project-2.md.
Proceed with refactoring (Phase 3)? [y/n]
