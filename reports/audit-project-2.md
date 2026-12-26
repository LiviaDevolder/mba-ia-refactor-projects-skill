# Architecture Audit Report — ecommerce-api-legacy

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-24

## Summary
CRITICAL: 7 | HIGH: 5 | MEDIUM: 3 | LOW: 4

## Findings

### #1 [CRITICAL] Operações administrativas e escrita em nome de terceiros sem autenticação (AP-04)
File: src/AppManager.js:40, src/AppManager.js:73-74, src/AppManager.js:80-129, src/AppManager.js:131-137
Description: `GET /api/admin/financial-report` e `DELETE /api/users/:id` não têm nenhuma verificação de credencial. No checkout, se o e-mail já existe (`SELECT id FROM users WHERE email = ?`), `processPaymentAndEnroll(user.id)` roda sem conferir a senha enviada em `pwd`.
Impact: Qualquer cliente lê faturamento e nomes dos alunos, apaga qualquer conta e cria matrícula e pagamento em nome de outra pessoa conhecendo só o e-mail.
Recommendation: Proteger `GET /api/admin/financial-report` com `requireAdmin` (`ADMIN_TOKEN` em `X-Admin-Token` ou `Authorization: Bearer`; sem token 401, token errado 403); proteger `DELETE /api/users/:id` com o mesmo middleware; no checkout de e-mail já cadastrado, exigir a senha correta em `pwd` antes de cobrar ou matricular (ausente ou errada 401, conta desativada 403); normalizar o e-mail (`trim` + minúsculas) antes de buscar e gravar (P-13).

### #2 [CRITICAL] Credenciais e chave de gateway hardcoded (AP-01)
File: src/utils.js:2-4
Description: `dbUser: "admin_master"`, `dbPass: "senha_super_secreta_prod_123"` e `paymentGatewayKey: "pk_live_1234567890abcdef"` estão literais no código.
Impact: Quem acessa o repositório obtém as credenciais de produção; a rotação exige alterar código e fazer deploy.
Recommendation: Remover os três literais do código; ler a chave do gateway de `PAYMENT_GATEWAY_KEY` em `src/config`; remover `dbUser` e `dbPass`, que não são usados; documentar as variáveis em `.env.example` com os segredos vazios (P-01).

### #3 [CRITICAL] Pagamento simulado aprovando qualquer cartão iniciado em 4 (AP-11)
File: src/AppManager.js:46-48
Description: `let status = cc.startsWith("4") ? "PAID" : "DENIED"` é a única decisão de pagamento, sem gateway e sem configuração que separe desenvolvimento de produção. Severidade elevada de HIGH para CRITICAL por estar no caminho de pagamento e exposta sem autenticação.
Impact: Qualquer texto começando em "4" matricula o cliente e registra pagamento `PAID` sem dinheiro algum.
Recommendation: Mover a decisão para um gateway atrás de interface única; ativar o gateway simulado somente com `PAYMENT_GATEWAY=simulated`; sem essa configuração responder 503 sem gravar usuário, matrícula ou pagamento; deixar a linha comentada no `.env.example` e escrevê-la nos comandos de desenvolvimento do README (P-17).

### #4 [CRITICAL] Número do cartão e chave do gateway gravados em log (AP-06)
File: src/AppManager.js:45
Description: `console.log(\`Processando cartão ${cc} na chave ${config.paymentGatewayKey}\`)` escreve o cartão completo e a chave `pk_live_` a cada checkout. Severidade elevada de HIGH para CRITICAL por expor dado de pagamento e segredo de infraestrutura.
Impact: Qualquer pessoa ou sistema com acesso aos logs obtém cartões completos e a chave do gateway.
Recommendation: Remover o número do cartão e a chave de qualquer saída de log; registrar no máximo os 4 últimos dígitos do cartão (P-06).

### #5 [CRITICAL] Armazenamento inseguro de senha (AP-05)
File: src/utils.js:17-23, src/AppManager.js:18, src/AppManager.js:68
Description: `badCrypto` repete os 2 primeiros caracteres do base64 da senha e trunca em 10, sem salt; o seed grava a senha `'123'` em texto puro; `badCrypto(p || "123456")` cria contas com senha padrão quando `pwd` não vem.
Impact: A "hash" é reversível em parte e colide para senhas com o mesmo começo; contas criadas sem senha ficam com uma senha conhecida.
Recommendation: Substituir `badCrypto` por `crypto.scrypt` com salt aleatório e comparação em tempo constante; gravar o usuário do seed com hash da mesma senha de exemplo; remover a senha padrão `"123456"` e responder 400 quando uma conta nova vier sem `pwd`; criar o usuário, a matrícula e o pagamento de exemplo somente com `SEED_DATABASE=true` (`false` no `.env.example`), mantendo os cursos sempre semeados (P-05).

### #6 [CRITICAL] Escrita sem transação e exclusão que deixa órfãos (AP-10)
File: src/AppManager.js:12-16, src/AppManager.js:50-63, src/AppManager.js:68-72, src/AppManager.js:133-135
Description: Usuário, matrícula, pagamento e `audit_logs` são gravados em `INSERT`s separados, sem `BEGIN/COMMIT`; o usuário é criado antes de o pagamento ser decidido; `DELETE FROM users` não trata `enrollments` nem `payments`, e nenhuma tabela declara FK. A própria resposta diz que "matrículas e pagamentos ficaram sujos no banco". Severidade elevada de HIGH para CRITICAL por estar no caminho de pagamento e exposta sem autenticação.
Impact: Falha no meio do checkout deixa matrícula sem pagamento; cartão recusado deixa conta criada; o relatório passa a mostrar `Unknown` após uma exclusão.
Recommendation: Decidir o pagamento antes de gravar qualquer linha; gravar usuário, matrícula, pagamento e log numa transação com rollback, sem expor dados não confirmados a leituras concorrentes; declarar as FKs `enrollments.user_id`, `enrollments.course_id` e `payments.enrollment_id` e ligar `PRAGMA foreign_keys`; trocar a exclusão física por soft delete (`users.deleted_at`), preservando o histórico no relatório; responder 404 para id inexistente ou já excluído; substituir a mensagem sobre dados sujos por `Usuário deletado` (P-14).

### #7 [CRITICAL] God Class `AppManager` (AP-03)
File: src/AppManager.js:4-139
Description: A classe cria a conexão, define o schema, semeia dados, registra as rotas, decide o pagamento, executa SQL e monta o relatório.
Impact: Nenhuma parte pode ser testada ou alterada isoladamente; qualquer mudança toca o mesmo arquivo.
Recommendation: Quebrar em `database/` (conexão e schema), `models/` por entidade, `services/` (gateway e hash), `controllers/` por domínio, `routes/` e `app.js` como composition root; apagar `AppManager.js` (P-03).

### #8 [HIGH] Validação de entrada incompleta, capaz de derrubar o processo (AP-14)
File: src/AppManager.js:29-35, src/AppManager.js:46, src/AppManager.js:132-133
Description: Só há checagem de presença de `usr`, `eml`, `c_id` e `card`; tipos, formatos e tamanhos não são validados. Com `card` numérico, `cc.startsWith` lança `TypeError` dentro de um callback do sqlite3, fora do alcance do Express. `req.params.id` vai direto ao `DELETE`. Severidade elevada de MEDIUM para HIGH por estar no caminho de pagamento e exposta sem autenticação.
Impact: Uma requisição anônima encerra o processo e apaga o banco em memória; dados incoerentes são gravados.
Recommendation: Validar tipo, formato e tamanho de `usr`, `eml`, `pwd` e `card`; exigir `c_id` e `:id` inteiros positivos dentro do limite de 64 bits; limitar o tamanho do corpo (413); responder 400 para JSON malformado ou profundo demais; manter `Bad Request` (400) para campos ausentes (P-10).

### #9 [HIGH] Regra de negócio e SQL dentro das rotas (AP-07)
File: src/AppManager.js:28-78, src/AppManager.js:80-129
Description: O handler de checkout tem cerca de 50 linhas com validação, consultas, decisão de pagamento, escrita e cache; o relatório calcula o faturamento dentro da rota.
Impact: A regra não é reutilizável nem testável sem HTTP.
Recommendation: Deixar nas rotas só extração de parâmetros e serialização; mover o caso de uso para `checkoutController`, `reportController` e `userController`, e o SQL para os models (P-04).

### #10 [HIGH] Configuração de execução fixa e exposta em todas as interfaces (AP-12)
File: src/app.js:12, src/utils.js:6
Description: `app.listen(config.port)` não informa host, então escuta em todas as interfaces; a porta `3000` é literal e não lê o ambiente.
Impact: Rotas sem proteção ficam acessíveis pela rede; não dá para mudar porta ou host sem editar código.
Recommendation: Ler `HOST` (padrão `127.0.0.1`) e `PORT` (padrão 3000) do ambiente e passar ambos ao `listen` (P-01).

### #11 [HIGH] Estado global mutável em módulo (AP-08)
File: src/utils.js:9-10, src/utils.js:12-15, src/utils.js:25
Description: `globalCache` e `totalRevenue` são `let` de módulo exportados; `logAndCache` muta `globalCache`, que nunca é lido.
Impact: Estado compartilhado entre requisições, crescimento de memória sem limite e testes acoplados.
Recommendation: Remover `globalCache`, `totalRevenue` e `logAndCache`, já que nada lê o cache; não deixar estado mutável em nível de módulo (P-16).

### #12 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:2, src/AppManager.js:7, src/app.js:8-10
Description: A classe instancia `new sqlite3.Database(':memory:')` no construtor e importa `config` e utilitários direto do módulo.
Impact: Não é possível trocar banco ou gateway em teste sem monkeypatch.
Recommendation: Criar conexão, models, services e controllers em `app.js` e injetá-los por parâmetro (P-04).

### #13 [MEDIUM] Error handling inconsistente e erros ignorados (AP-15)
File: src/AppManager.js:38, src/AppManager.js:57, src/AppManager.js:92, src/AppManager.js:104-106, src/AppManager.js:133-135, src/app.js:5-10
Description: Erro de banco vira 404 na linha 38; os callbacks das linhas 57, 92, 104, 106 e 133 ignoram `err`; não há middleware de erro central.
Impact: Falhas são relatadas como sucesso, ou `enrollments.length` lança exceção e derruba o processo; o Express devolve HTML em inglês para JSON malformado.
Recommendation: Criar `errorHandler` central com erros de domínio, preservando as respostas em texto puro e os status atuais, com mensagem genérica em 500 e mensagens do parser no idioma da API (P-07).

### #14 [MEDIUM] Callback hell com contadores manuais (AP-17)
File: src/AppManager.js:26, src/AppManager.js:37-77, src/AppManager.js:83-128
Description: Até 5 níveis de callbacks, `const self = this` e contadores `coursesPending`/`enrPending` para sincronizar o relatório.
Impact: Fluxo difícil de ler, ordem do relatório não determinística e risco de resposta dupla ou ausente.
Recommendation: Envolver o driver em Promises e usar `async/await` em toda a cadeia (P-09).

### #15 [MEDIUM] Queries N+1 no relatório financeiro (AP-13)
File: src/AppManager.js:89-127
Description: Para cada curso há um `db.all` de matrículas e, para cada matrícula, um `db.get` de usuário e outro de pagamento.
Impact: O número de consultas cresce com o volume de matrículas.
Recommendation: Substituir por uma única consulta com `LEFT JOIN` e agrupar em memória (P-08).

### #16 [LOW] Código morto e valores não usados (AP-22)
File: src/utils.js:2-3, src/utils.js:5, src/utils.js:10, src/utils.js:25, src/AppManager.js:2
Description: `dbUser`, `dbPass` e `smtpUser` nunca são lidos; `totalRevenue` é exportado e importado sem uso.
Impact: Ruído que sugere integrações inexistentes.
Recommendation: Remover configurações, variáveis e imports sem uso (P-15).

### #17 [LOW] Magic numbers e strings soltos (AP-19)
File: src/AppManager.js:46, src/AppManager.js:48, src/AppManager.js:68, src/AppManager.js:108, src/utils.js:19, src/utils.js:22
Description: `"4"`, `"PAID"`, `"DENIED"`, `"123456"`, `10000` e `10` aparecem no meio da lógica.
Impact: A regra fica implícita e sujeita a divergência.
Recommendation: Extrair status de pagamento e limites para constantes nomeadas (P-12).

### #18 [LOW] Nomenclatura ruim (AP-20)
File: src/AppManager.js:4, src/AppManager.js:29-33, src/utils.js:17
Description: Variáveis `u`, `e`, `p`, `cid`, `cc`; nomes enganosos `AppManager` e `badCrypto`.
Impact: Leitura mais lenta e mais propensa a erro.
Recommendation: Renomear só internamente, mantendo os campos `usr`, `eml`, `pwd`, `c_id` e `card` do contrato (P-15).

### #19 [LOW] `console.log` como mecanismo de log (AP-21)
File: src/AppManager.js:45, src/app.js:13, src/utils.js:13
Description: Logs por `console.log`, sem nível nem formato.
Impact: Não há como filtrar ou controlar a saída.
Recommendation: Usar um logger pequeno com níveis, sem dados sensíveis (P-15).

================================
Total: 19 findings
================================
```

## Deprecated APIs
Nenhuma API deprecated encontrada para Node.js 22 / Express 4.22.1. As APIs de callback do `sqlite3` são um idioma antigo, não deprecated (tratado no finding #14).

| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| — | — | — |

## Proposed MVC structure (preview da Fase 3)
```
src/
├── server.js               # entry point: createApp() + listen(HOST, PORT)
├── app.js                  # composition root
├── config/index.js         # variáveis de ambiente
├── database/               # connection.js (Promises + transação), schema.js (tabelas, FKs, seed)
├── models/                 # user, course, enrollment, payment, auditLog
├── controllers/            # checkout, report, user
├── services/               # paymentGateway, passwordHasher
├── routes/                 # checkout, admin, user
├── middlewares/            # auth (requireAdmin), errorHandler
└── utils/                  # errors, validators, constants, logger, asyncHandler
```

Phase 2 complete. Report saved to /Users/liviadevolder/Desktop/Projetos/FullCycle/Desafios-Tecnicos/mba-ia-refactor-projects-skill/reports/audit-ecommerce-api-legacy.md.
Proceed with refactoring (Phase 3)? [y/n]
