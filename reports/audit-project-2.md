# Architecture Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1 (manifesto ^4.18.2) + sqlite3 5.1.7
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-22

## Summary
CRITICAL: 5 | HIGH: 7 | MEDIUM: 4 | LOW: 4

## Findings

### #1 [CRITICAL] Credenciais hardcoded no código (AP-01)
File: src/utils.js:2-5
Description: O objeto `config` traz `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"`, `paymentGatewayKey: "pk_live_1234567890abcdef"` e `smtpUser` como literais. Só `paymentGatewayKey` é lida, e apenas para ser impressa no log (src/AppManager.js:45). Os valores continuam no histórico do git: revogá-los nos provedores é uma ação humana, fora desta refatoração.
Impact: Quem tem acesso ao repositório obtém a senha de banco e a chave de pagamento marcadas como de produção.
Recommendation: Remover do código `dbUser`, `dbPass`, `paymentGatewayKey` e `smtpUser`, que nenhuma funcionalidade usa; criar `src/config/index.js` lendo a configuração de `process.env`; criar `.env.example` sem valor utilizável para `ADMIN_TOKEN` (P-01)

### #2 [CRITICAL] Endpoints administrativo e destrutivo sem autenticação (AP-04)
File: src/AppManager.js:80, src/AppManager.js:131
Description: `GET /api/admin/financial-report` devolve faturamento, nome dos alunos e valores pagos, e `DELETE /api/users/:id` apaga qualquer conta. Nenhum dos dois passa por middleware de autenticação.
Impact: Qualquer cliente lê o relatório financeiro e apaga todas as contas iterando os ids.
Recommendation: Criar o middleware `requireAdmin`, que compara em tempo constante o token recebido em `X-Admin-Token` ou `Authorization: Bearer` com `ADMIN_TOKEN`; aplicá-lo a `GET /api/admin/financial-report`; aplicá-lo a `DELETE /api/users/:id`; responder 401 sem token e 403 com token errado; negar acesso quando `ADMIN_TOKEN` não estiver configurado (P-13)

### #3 [CRITICAL] Dados de cartão e chave do gateway gravados no log (AP-06)
File: src/AppManager.js:45
Description: `console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`)` imprime o número completo do cartão e a chave de pagamento a cada checkout. Severidade elevada de HIGH para CRITICAL porque é dado de pagamento e segredo de infraestrutura.
Impact: Todo leitor ou agregador de logs acessa cartões completos e a chave do gateway.
Recommendation: Remover o número completo do cartão do log, registrando só os 4 últimos dígitos; remover a chave do gateway do log (P-06)

### #4 [CRITICAL] Armazenamento inseguro de senha (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha e corta em 10, sem salt. Só os primeiros 12 bits da senha influenciam o resultado (`123` e `12zzz` geram o mesmo `MTMTMTMTMT`). O seed grava `'123'` em texto puro, e uma conta criada sem `pwd` recebe a senha padrão `"123456"`.
Impact: Há no máximo 4096 valores de hash possíveis, então as senhas são quebradas na hora se o banco vazar; contas sem senha informada têm senha conhecida.
Recommendation: Criar `src/services/passwordHasher.js` com `crypto.scrypt` e salt aleatório por senha; remover `badCrypto`; gravar no seed o hash da mesma senha de exemplo; remover a senha padrão `"123456"`, respondendo 400 quando `pwd` faltar no checkout (P-05)

### #5 [CRITICAL] God Class AppManager (AP-03)
File: src/AppManager.js:4-139
Description: `AppManager` abre a conexão (linha 7), cria o schema (12-16), faz seed (18-21), registra as rotas (25-138), decide o pagamento (46), executa todo o SQL e formata as respostas, para cinco tabelas.
Impact: Qualquer mudança mexe na mesma classe e nenhuma parte pode ser testada isoladamente.
Recommendation: Remover `src/AppManager.js` e `src/utils.js`; mover conexão e schema/seed para `src/database/`; criar um model por entidade em `src/models/`; criar um controller por domínio em `src/controllers/`; criar um router por domínio em `src/routes/` (P-03)

### #6 [HIGH] Pagamento aprovado por regra simulada em código de produção (AP-11)
File: src/AppManager.js:46
Description: `cc.startsWith("4") ? "PAID" : "DENIED"` decide o pagamento. Não há cobrança nem gateway abstraído, e nada distingue desenvolvimento de produção.
Impact: Qualquer texto iniciado por "4" libera a matrícula sem pagamento e infla o faturamento.
Recommendation: Isolar a simulação em `src/services/paymentGateway.js`, atrás de uma interface `charge`; ativá-la somente com `PAYMENT_GATEWAY=simulated`; responder 503 no checkout, sem gravar nada, quando essa configuração faltar (P-17)

### #7 [HIGH] Checkout em nome de outro usuário só com o e-mail (AP-11)
File: src/AppManager.js:40, src/AppManager.js:73-75
Description: Quando o `eml` já existe, o checkout usa `user.id` diretamente e ignora `pwd`. Mantido em HIGH, e não CRITICAL, porque a rota não devolve dados da conta da vítima.
Impact: Quem souber o e-mail de um cliente cria matrículas, pagamentos e registros de auditoria na conta dele.
Recommendation: Verificar `pwd` contra o hash armazenado quando o e-mail já tem conta; responder 401, sem gravar nada, quando a senha não conferir (P-13)

### #8 [HIGH] Escrita multi-etapa sem transação e exclusão que deixa órfãos (AP-10)
File: src/AppManager.js:14-15, src/AppManager.js:50-63, src/AppManager.js:69-72, src/AppManager.js:133-135
Description: Usuário, matrícula, pagamento e auditoria são gravados em `db.run` separados, sem `BEGIN/COMMIT`. O `DELETE` remove só a linha de `users`, e a própria resposta admite que "as matrículas e pagamentos ficaram sujos no banco". `user_id`, `course_id` e `enrollment_id` não têm FK.
Impact: Uma falha no meio do checkout deixa matrícula sem pagamento; excluir um usuário corrompe o histórico financeiro, que passa a mostrar 'Unknown'.
Recommendation: Gravar usuário, matrícula, pagamento e auditoria numa única transação com rollback; declarar as FKs de `enrollments.user_id`, `enrollments.course_id` e `payments.enrollment_id`; ligar `PRAGMA foreign_keys`; trocar o `DELETE` por soft delete com a coluna `users.deleted_at`, preservando matrículas e pagamentos; impedir que conta excluída seja usada em novo checkout (P-14)

### #9 [HIGH] Entrada não validada derruba o processo (AP-14)
File: src/AppManager.js:12, src/AppManager.js:29-35, src/AppManager.js:40, src/AppManager.js:46, src/AppManager.js:68
Description: O checkout só checa se os campos existem. Um `card` numérico faz `cc.startsWith` lançar `TypeError`, e um `pwd` numérico faz o mesmo em `Buffer.from(pwd)`; ambos ocorrem dentro de callback do sqlite3, fora do alcance do Express. O e-mail não é normalizado, não tem formato validado nem `UNIQUE`. Severidade elevada de MEDIUM para HIGH: está no caminho de pagamento e é explorável sem autenticação.
Impact: Uma única requisição anônima com `"card": 4111` encerra a aplicação e, com banco em memória, perde todos os dados; `A@x.com` e `a@x.com` viram contas distintas.
Recommendation: Criar `src/utils/validators.js` validando tipo e formato de `usr`, `eml`, `pwd`, `c_id` e `card`, com 400 para entrada inválida; normalizar o e-mail com trim e minúsculas; criar índice único de e-mail para contas ativas (P-10)

### #10 [HIGH] Regra de negócio e SQL dentro das rotas (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129, src/AppManager.js:131-137
Description: O handler de checkout tem 51 linhas com validação, consultas, decisão de pagamento, criação de usuário e auditoria. O do relatório tem 50 linhas e calcula o faturamento dentro de callbacks HTTP.
Impact: As regras de checkout e faturamento não podem ser testadas nem reutilizadas sem subir o servidor HTTP.
Recommendation: Mover as regras para `CheckoutController`, `ReportController` e `UserController`, que não recebem `req`/`res`; mover todo o SQL para os models; deixar nas rotas só extração de parâmetros e resposta (P-04)

### #11 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:2, src/AppManager.js:7, src/app.js:8-10
Description: O construtor instancia `new sqlite3.Database(':memory:')`, e as rotas chamam diretamente `config`, `badCrypto` e `logAndCache` importados do módulo.
Impact: Não é possível trocar banco, hash ou gateway num teste sem monkeypatch.
Recommendation: Criar em `src/app.js` a composition root `createApp`, que instancia banco, models, services e controllers; injetar as dependências pelos construtores; separar o `listen` em `src/server.js` (P-04)

### #12 [HIGH] Estado global mutável em módulo (AP-08)
File: src/utils.js:9-15, src/utils.js:25, src/AppManager.js:59
Description: `globalCache` e `totalRevenue` são variáveis de módulo exportadas. `logAndCache` grava `last_checkout_<id>` em `globalCache` a cada checkout, mas nada lê esse cache.
Impact: Memória cresce sem limite com o número de usuários e o estado é compartilhado entre todos os consumidores do módulo, sem benefício algum.
Recommendation: Remover `globalCache`; remover `totalRevenue`; remover `logAndCache` e sua chamada no checkout (P-16)

### #13 [MEDIUM] Queries N+1 no relatório financeiro (AP-13)
File: src/AppManager.js:83, src/AppManager.js:89-127
Description: Para cada curso há uma consulta de matrículas e, para cada matrícula, uma de usuário e outra de pagamento.
Impact: São 1 + C + 2×M consultas; com 10 cursos e 1.000 matrículas, 2.011 consultas por requisição.
Recommendation: Trocar por uma única consulta com `LEFT JOIN`, agrupada em memória (P-08)

### #14 [MEDIUM] Error handling inconsistente (AP-15)
File: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:92-93, src/AppManager.js:104-106, src/AppManager.js:133-135
Description: Erro de banco na busca do curso vira 404. `err` é ignorado na auditoria, no relatório e na exclusão. Se a consulta de matrículas falhar, `enrollments.length` lança `TypeError` fora do Express. Não há middleware central de erro.
Impact: Falhas de banco aparecem como sucesso ou 404, ou derrubam o processo; excluir id inexistente responde 200.
Recommendation: Criar exceções de domínio e um middleware central em `src/middlewares/errorHandler.js`, mantendo o formato de texto puro dos erros atuais; propagar erros com `asyncHandler`; responder 404 ao excluir usuário inexistente (P-07)

### #15 [MEDIUM] Callback hell (AP-17)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128
Description: O checkout aninha até 6 níveis de callback, com `const self = this` para escapar de `function(){}`. O relatório sincroniza com os contadores manuais `coursesPending` e `enrPending`.
Impact: Fluxo difícil de seguir; um contador errado deixa a requisição pendurada ou responde duas vezes.
Recommendation: Criar um wrapper Promise sobre o driver em `src/database/connection.js` e usar `async/await` em toda a cadeia (P-09)

### #16 [MEDIUM] Porta e bind fixos no código (AP-12)
File: src/utils.js:6, src/app.js:12
Description: `port: 3000` é literal e `app.listen(config.port)` escuta em todas as interfaces. Severidade reduzida de HIGH para MEDIUM: não há debug ligado nem CORS aberto.
Impact: Não é possível trocar a porta sem editar código, e a aplicação fica exposta à rede local por padrão.
Recommendation: Ler `PORT` (padrão 3000) e `HOST` (padrão 127.0.0.1) do ambiente (P-01)

### #17 [LOW] Nomenclatura ruim (AP-20)
File: src/AppManager.js:29-33, src/AppManager.js:52, src/AppManager.js:89, src/utils.js:17
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`, `enrId` e `c`; nomes enganosos como `AppManager`, `utils` (que guarda config) e `badCrypto`.
Impact: Dificulta a leitura do fluxo de pagamento.
Recommendation: Renomear internamente, preservando `usr`, `eml`, `pwd`, `c_id` e `card` no contrato externo (P-15)

### #18 [LOW] Magic strings e números de negócio (AP-19)
File: src/AppManager.js:46, src/AppManager.js:48, src/AppManager.js:108, src/utils.js:19-22
Description: Os literais `"4"`, `"PAID"` e `"DENIED"` aparecem no meio da lógica, assim como `10000`, `2` e `10` no hash caseiro.
Impact: Um erro de digitação num status muda o faturamento sem nenhum aviso.
Recommendation: Extrair os status de pagamento e o prefixo aprovado na simulação para constantes nomeadas (P-12)

### #19 [LOW] console.log como mecanismo de log (AP-21)
File: src/AppManager.js:45, src/app.js:13, src/utils.js:13
Description: Todo o log é feito com `console.log`, sem nível nem estrutura.
Impact: Não dá para filtrar por severidade nem processar os logs automaticamente.
Recommendation: Criar um logger estruturado com níveis em `src/utils/logger.js` (P-15)

### #20 [LOW] Imports e configuração sem uso (AP-22)
File: src/AppManager.js:2, src/utils.js:2-5, src/utils.js:10
Description: `totalRevenue` é importado em `AppManager` e nunca usado; `dbUser`, `dbPass` e `smtpUser` não têm leitores.
Impact: Sugere funcionalidades que não existem.
Recommendation: Remover os imports e as chaves sem uso (P-15)

================================
Total: 20 findings
================================
```

## Deprecated APIs

Nenhuma API deprecated encontrada para Node.js 22 / Express 4.22.1. `Buffer.from`, `express.json()` e `app.delete()` são as formas atuais. Os callbacks aninhados do `sqlite3` são um idioma antigo, não uma API deprecated (ver #15).

## Proposed MVC structure (preview da Fase 3)

```
ecommerce-api-legacy/
├── package.json
├── .env.example
└── src/
    ├── server.js                  # entry point: createApp() + listen
    ├── app.js                     # composition root
    ├── config/index.js
    ├── database/                  # connection.js, schema.js, seed.js
    ├── models/                    # user, course, enrollment, payment, auditLog, report
    ├── controllers/               # checkout, report, user
    ├── services/                  # paymentGateway.js, passwordHasher.js
    ├── routes/                    # checkout, report, user (camada View)
    ├── middlewares/               # auth.js, errorHandler.js
    └── utils/                     # errors, validators, constants, logger, asyncHandler
```

Phase 2 complete. Report saved to ../reports/audit-project-2.md.
Proceed with refactoring (Phase 3)? [y/n]
