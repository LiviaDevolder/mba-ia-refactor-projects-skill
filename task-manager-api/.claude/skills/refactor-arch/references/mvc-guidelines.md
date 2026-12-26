# Guidelines de Arquitetura — MVC alvo (Fase 3)

## 1. Camadas e responsabilidades

Para uma API backend, o MVC fica assim:

| Camada | Responsabilidade | Pode depender de | **Não** pode |
|---|---|---|---|
| **Config** (`config/`) | Ler variáveis de ambiente (com defaults de desenvolvimento não secretos), expor um objeto de configuração | — | Conter segredos reais; ter lógica de negócio |
| **Model** (`models/`) | Representar entidades e **acessar dados** (SQL parametrizado, ORM, repositórios). Regras intrínsecas da entidade (ex.: `is_overdue()`, `check_password()`) e serialização **segura** (`to_dict` sem campos sensíveis) | Conexão de banco (injetada), config | Conhecer HTTP (`request`, `res`, status codes); enviar e-mail; formatar respostas HTTP |
| **Controller** (`controllers/`) | **Fluxo da aplicação** e regras de negócio do caso de uso: valida entrada, orquestra models e services, decide o resultado, lança exceções de domínio | Models, services, validators | Montar SQL; acessar `request`/`res` diretamente (recebe dados já extraídos) |
| **View / Routes** (`views/` ou `routes/`) | Camada HTTP: mapear método+path → controller, extrair parâmetros/body, chamar o controller e serializar a resposta (JSON + status) | Controllers | Conter regra de negócio ou queries |
| **Services** (`services/`, opcional) | Integrações e efeitos colaterais (e-mail, notificação, gateway de pagamento), atrás de uma interface simples | Config | Ser instanciados dentro de models |
| **Middlewares** (`middlewares/`) | Error handler central, autenticação/autorização, logging de request | Config | Regra de negócio |
| **Composition root** (`app.py` / `app.js`) | Criar o app, carregar config, criar conexão, **instanciar e injetar** dependências, registrar rotas e middlewares | Tudo | Conter rotas ou regra de negócio inline |

**Direção de dependência**: `routes → controllers → models/services → database/config`. Nunca o contrário. Nada importa a camada de rotas.

## 2. Estrutura alvo por stack

### Python / Flask

```
<projeto>/
├── app.py                      # entry point fino: create_app() + app.run(host/port/debug da config)
├── requirements.txt
├── .env.example
├── seed.py                     # (se existir) usa create_app() + models
└── src/
    ├── __init__.py
    ├── app.py                  # composition root: create_app(config=None)
    ├── config/
    │   ├── __init__.py
    │   └── settings.py         # class Settings: lê os.environ
    ├── database.py             # conexão por request (flask.g) ou extensão do ORM + init_db/seed
    ├── models/                 # um arquivo por entidade/agregado (produto_model.py, usuario_model.py...)
    ├── controllers/            # um arquivo por domínio (produto_controller.py...)
    ├── services/               # integrações (notification_service.py, payment_gateway.py)
    ├── views/                  # Blueprints por domínio (produto_routes.py...) — ou routes/
    ├── middlewares/
    │   ├── error_handler.py    # @app.errorhandler + exceções de domínio → JSON
    │   └── auth.py             # decorator require_admin (token via config)
    └── utils/                  # validators, constantes, helpers puros
```

- Rode a aplicação como antes (`python app.py`) — o comando documentado no README original deve continuar funcionando.
- Se o projeto já usa um nome de pasta para a camada HTTP (ex.: `routes/`), **mantenha esse nome** em vez de renomear para `views/`.

### Node.js / Express

```
<projeto>/
├── package.json                # "main" e "start" apontando para src/server.js
├── .env.example
└── src/
    ├── server.js               # entry point: createApp() + app.listen(config.port)
    ├── app.js                  # composition root: cria db, repos, services, controllers, routers
    ├── config/index.js         # lê process.env
    ├── database/
    │   ├── connection.js       # abre o banco, wrapper Promise (run/get/all)
    │   └── schema.js           # CREATE TABLE + seed
    ├── models/                 # repositórios por entidade (userModel.js, courseModel.js...)
    ├── controllers/            # um por domínio (checkoutController.js...)
    ├── services/               # paymentGateway.js, passwordHasher.js, cache.js
    ├── routes/                 # express.Router por domínio (= camada View)
    └── middlewares/
        ├── errorHandler.js     # (err, req, res, next)
        └── auth.js             # requireAdmin
```

- `npm start` deve continuar subindo a aplicação.
- Use `async/await` em toda a cadeia (wrapper Promise no driver de callbacks).
- Rotas usam um helper `asyncHandler(fn)` para encaminhar erros ao error handler.

### Outras stacks

Aplique o mesmo mapeamento de camadas com a convenção da linguagem (ex.: Go: `internal/config`, `internal/models`, `internal/controllers`, `internal/http/routes`; Java/Spring: `config`, `model`/`repository`, `service`, `controller`).

## 3. Contrato de preservação de comportamento

O cliente da API não pode perceber a refatoração, **exceto** pelas mudanças de segurança abaixo. Toda mudança aplicada deve ser listada em "Contract changes" no resumo final.

> **Regra de prioridade.** Preservar o contrato **nunca** justifica manter o impacto de um finding CRITICAL ou HIGH. Se eliminar o impacto exige mudar o contrato (exigir credencial, responder 401/403/409, soft delete, **remover uma rota**), faça a mudança, escolhendo a **menor** que elimina o impacto **por inteiro** e cumpre a recomendação do relatório, e liste-a em "Contract changes". Quem tem a credencial certa continua conseguindo usar todos os fluxos legítimos.

**Preserve sempre**
- Paths e métodos HTTP (única exceção: rotas que executam código do cliente, removidas conforme a seção 3.4), nomes de campos de request (mesmo os ruins, ex.: `usr`, `eml`, `c_id` — renomeie só as variáveis internas).
- Shape do JSON de sucesso e status codes de sucesso (200/201).
- Mensagens de erro de validação já existentes e seus status (400/404/409).
- Formato de resposta de erro de cada projeto (ex.: `{"erro": ...}` vs `{"error": ...}`) — o error handler central deve produzir o **mesmo formato** que o projeto já usava.
- Dados de seed e credenciais de exemplo (o login com as credenciais de seed deve continuar funcionando).
- Porta padrão (lida da config com default igual à original).

**Mudanças permitidas (segurança/correção)**
| Situação | Comportamento novo |
|---|---|
| Campo sensível na resposta (`senha`, `password`, hash, `secret_key`, `db_path`) | Campo removido da resposta |
| Escrita sem autorização (seção 3.1) | Mesmo path/método, exige a credencial da seção 3.1: sem credencial → 401, credencial sem permissão → 403 |
| Endpoint que executa SQL, comando ou código recebido no request (ex.: `/admin/query`) | **Rota removida** (seção 3.4): responde 404, com ou sem credencial. Não a mantenha com autenticação, só com `SELECT`, em conexão somente leitura nem atrás de flag |
| Endpoint administrativo/destrutivo com operação fixa (reset, relatórios administrativos) | Mesmo path/método, protegido por `require_admin` (token `ADMIN_TOKEN` da config via header `X-Admin-Token` / `Authorization: Bearer`). Sem token → 401; token errado → 403 |
| Senha em texto puro / MD5 | Hash forte (Werkzeug `generate_password_hash` / `crypto.scrypt`); seeds gravam hash da mesma senha de exemplo |
| Erro interno | 500 com mensagem genérica no formato do projeto, detalhe só no log |
| Entrada inválida que antes gerava 500 (ex.: body vazio, tipo errado, JSON aninhado demais) | 400 com mensagem de validação |
| Erro do framework (404, 405, 413, 415, JSON malformado) em HTML ou em outro idioma | Mesmo status, no formato de erro do projeto e no idioma das demais mensagens da API |
| Entrada inválida que antes era aceita e gravava dado incoerente (ex.: quantidade negativa, e-mail duplicado, atualização de id inexistente) | 400/404/409, desde que cada caso seja listado em "Contract changes" |
| Token falso (`fake-jwt-token-<id>`) | Token assinado com expiração (itsdangerous/JWT/HMAC) no **mesmo campo** da resposta, e verificado pelas rotas da seção 3.1 |
| Login que não emite credencial | Acrescenta o campo `token` à resposta de sucesso (campo novo não quebra clientes) |
| Simulação de segurança em produção (pagamento aprovado por regra trivial) | Seção 3.3: só com configuração explícita de desenvolvimento; sem ela, falha fechada |
| Exclusão que deixava órfãos | Tratamento de dependentes da seção 3.2 (cascata, soft delete ou 409), em transação |
| Debug ligado / bind fixo | Lidos da config (`DEBUG=false` por padrão, `HOST`, `PORT`) |

### 3.1 Autorização por tipo de operação

Classifique **cada** endpoint do inventário numa linha desta tabela e aplique a credencial correspondente. Não adicione credencial a leituras públicas.

| Operação | Quem pode | Credencial |
|---|---|---|
| Leitura pública não sensível (catálogo, categorias, health sem números do negócio; sem campos sensíveis, sem dados ligados a uma pessoa e sem contagens/totais de dados protegidos) | Qualquer cliente | nenhuma |
| Leitura de dados pessoais (e-mail, papel, recursos de um usuário: pedidos, tarefas), **em qualquer rota**, inclusive listagens e buscas gerais que já eram públicas | O próprio usuário ou admin; listagem de usuários só admin; listagem geral de recursos devolve só os próprios a quem não é admin | Token de usuário ou admin. Se o relatório cita a exposição dessas leituras, elas **não** são "leitura pública" |
| Cadastro de conta e login | Qualquer cliente | nenhuma (campos de privilégio no cadastro, ex.: `role`, só são aceitos de admin; de outros → 403) |
| Alterar ou apagar a própria conta (nome, e-mail, **senha**) ou recursos de um usuário (pedidos, tarefas atribuídas a ele); agir em nome de um usuário (ex.: criar pedido com `usuario_id`) | O próprio usuário ou admin | Token de usuário emitido pelo login |
| Mudar privilégio ou estado de conta (`role`, `tipo`, `is_admin`, `active`) | Só admin | Token de usuário com papel admin, ou `ADMIN_TOKEN` |
| Operação administrativa ou sobre dados de terceiros (reset, relatórios financeiros, apagar contas, gerir catálogo, alterar status de pedidos, apagar categorias) | Só admin | idem |

**A proteção segue o dado, não a rota.** Antes de fechar a autorização, liste para cada dado protegido **todas** as rotas que o entregam, direto ou derivado: listagem, busca, detalhe, estatísticas, contadores embutidos em outro recurso (`task_count`), health check, mensagens de erro. Uma métrica que um relatório só mostra ao admin não pode sair por `/stats` ou `/health` sem credencial. Numa rota que continua pública, remova os campos derivados de dado protegido (ou devolva-os só a quem tem a credencial) e liste a mudança em "Contract changes".

- **Token de usuário**: se o login já devolve um token, mesmo falso, passe a emitir um token assinado com expiração **no mesmo campo**; se não devolve nada, acrescente o campo `token`. Um middleware `require_user` lê `Authorization: Bearer <token>`, valida assinatura e expiração, carrega o usuário e recusa usuário inativo (403).
- **Dono do recurso**: a checagem fica no controller (`if atual.id != alvo_id and not atual.is_admin: raise ForbiddenError`), não na rota.
- **Admin**: aceite `ADMIN_TOKEN` (automação/operação) **ou** o token de um usuário cujo papel é admin.
- Sem credencial → 401; credencial válida sem permissão → 403; no formato de erro do projeto.
- Na dúvida entre duas linhas, escolha a que elimina o impacto descrito no relatório.
- **Troca de senha** por quem não é admin exige a senha atual (ex.: `current_password`); sem ela, um token roubado toma a conta.
- **E-mail como identidade**: normalize (`strip().lower()`) no cadastro, na alteração e no login, para não existirem duas contas com o mesmo e-mail.
- **Dono não perde o recurso**: usuário comum que cria ou edita um recurso sem informar dono fica como dono; só admin deixa um recurso sem dono.
- **Segredos de exemplo**: o `.env.example` não traz valor utilizável para `SECRET_KEY`, `ADMIN_TOKEN` ou senhas (deixe vazio, com o comando para gerar). Um valor publicado no repositório permite forjar tokens de admin, que é o mesmo impacto do segredo hardcoded.
- **Dados de exemplo** (usuários do seed, inclusive admin com senha conhecida) só são criados quando ligados explicitamente (ex.: `SEED_DATABASE=true` na linha de comando); o padrão é não semear, e o `.env.example` traz `false` quando o seed cria qualquer usuário com senha conhecida.
- **Bind padrão** `127.0.0.1` em toda stack (no Node, passe o host para `listen`).

### 3.2 Exclusão com dependentes

Antes de mudar um `DELETE`, liste **todas** as tabelas que referenciam a entidade: FKs declaradas **e** colunas `<entidade>_id` sem FK (ex.: `itens_pedido.produto_id`). Para cada dependente:

| Dependente | Tratamento |
|---|---|
| Pertence ao registro e não tem valor sozinho (tarefas do usuário apagado) | Cascata na mesma transação |
| Histórico que precisa sobreviver (itens de pedido, pagamentos, notas fiscais) | **Soft delete** do pai (`ativo = 0` ou `deleted_at`; use a coluna se já existir): o `DELETE` responde como antes, o pai some das leituras públicas (GET por id → 404, fora de listagens e buscas) e não pode ser usado em operações novas (ex.: pedido com produto inativo → 400). O histórico continua íntegro e legível. Se o domínio proíbe apagar, use 409 |
| Referência opcional | Anular a FK na mesma transação |

Nunca deixe linha apontando para id inexistente. A Fase 3 confere isso com uma query de órfãos depois do `DELETE`.

**Vale também sob concorrência.** Tratar os dependentes no código não basta: uma criação simultânea entra entre o tratamento e o `DELETE`. Quem garante a integridade é o banco:

- As referências têm FK declarada **e imposta**. O SQLite só impõe com `PRAGMA foreign_keys = ON` em **cada** conexão, inclusive as abertas por ORM (ver P-14).
- Uma violação de FK, ou um registro apagado por outra requisição no meio desta, responde 4xx (404 ou 409) no formato do projeto, nunca 500.
- A validação dispara o `DELETE` do pai junto com várias criações de dependentes, em repetidas rodadas (seção de validação do SKILL.md).

Vale para todo `DELETE` físico com dependentes, mesmo que o relatório não tenha um finding de integridade.

### 3.3 Simulações de segurança

Lógica de mentira em código de produção (pagamento aprovado pelo prefixo do cartão, token previsível) é impacto HIGH. Isole a simulação atrás da mesma interface da implementação real e só a ative com configuração explícita de desenvolvimento (ex.: `PAYMENT_GATEWAY=simulated`, escrita nos comandos de desenvolvimento do README; no `.env.example` ela fica comentada, para que copiar o arquivo não ligue a simulação). Sem essa configuração, a aplicação **falha fechada**: não sobe, ou recusa a operação (ex.: 503), em vez de aprovar. A validação confere os dois modos.

### 3.4 Execução de código do cliente: remover a rota

Um endpoint que executa SQL, comando de shell, expressão ou código vindo do request não tem versão segura. Com autenticação de admin e um único `SELECT`, ele ainda lê qualquer tabela, inclusive hash de senha e dados pessoais, e contorna toda a autorização da seção 3.1. Por isso:

1. **Remova a rota** e tudo o que só existia para ela: handler, método de controller e de model, conexão somente leitura, validador, variável de configuração, exemplo em `*.http` e menção no README. Ela passa a responder 404 com qualquer credencial.
2. **Não crie substituto** (flag, allowlist de queries, "só em desenvolvimento"). Consulta ad hoc se faz com o cliente do banco, fora da API.
3. Liste a remoção em "Contract changes" e conte a rota à parte na comparação com a baseline (`<status> → 404, removida`).

Isso vale só para execução de código do cliente. Operações administrativas fixas (reset, relatório) continuam existindo, protegidas por `require_admin`, a menos que o relatório recomende removê-las.

### 3.5 Entrada hostil e limites

Vale para **todo** endpoint, mesmo que o relatório não cite o caso:

- **Número do cliente tem mínimo e máximo de domínio** (preço, quantidade, estoque, desconto, prioridade), além do tipo. Finito não basta: um valor enorme e válido estoura somas e multiplicações depois. Escolha um teto plausível para o domínio, em constante nomeada.
- **Nenhuma resposta contém `Infinity` ou `NaN`** (não é JSON válido), nem em valores derivados (totais, faturamento, médias), inclusive com dados antigos já gravados no banco.
- **Corpo tem tamanho máximo** (413) e **profundidade tratada**: JSON com 100 mil níveis de aninhamento responde 400, nunca 500 (capture o erro de recursão do parser).
- **Texto** tem tamanho máximo e não aceita objeto, lista ou número; coleções (itens de um pedido) têm quantidade máxima.
- **Erros do framework** saem no formato e no idioma da API, sem texto padrão em outra língua.

### 3.6 Dados que já existem

Se a refatoração muda o formato de algo gravado (hash de senha, colunas novas, soft delete), um banco criado pelo código **original** precisa continuar funcionando depois dela: migre no boot ou converta no primeiro login bem-sucedido (verifica no formato antigo e regrava no novo). Vale para qualquer formato antigo, texto puro ou hash fraco. Teste com um banco gerado pelo código original sempre que o banco persistir em disco.

## 4. Regras para projetos já parcialmente organizados

1. Mapeie cada pasta existente para a camada MVC equivalente (ex.: `routes/` = View, `models/` = Model, `services/` = Services, `utils/` = utils).
2. Mova para `controllers/` toda regra de negócio e acesso a dados que estiver nas rotas.
3. Concentre regras duplicadas no lugar certo (ex.: cálculo de "overdue" → método do model; validações → `utils/validators`/schemas).
4. Use helpers existentes em vez de duplicá-los; apague helpers mortos.
5. Corrija o que estiver errado dentro da camada certa (ex.: `to_dict` expondo senha, hash MD5) sem mover à toa.
6. Introduza `config/`, `middlewares/error_handler` e a composition root (`create_app`) se não existirem.

## 5. Checklist de conformidade (verifique antes de validar)

- [ ] Nenhum segredo literal no código; `.env.example` documenta as variáveis
- [ ] Nenhuma rota contém SQL/ORM ou regra de negócio
- [ ] Controllers não importam `request`/`res` do framework
- [ ] Models não conhecem HTTP
- [ ] Um único error handler central; nenhum `except:`/`catch` que devolve `str(e)` ao cliente
- [ ] Composition root injeta dependências; nenhum estado global mutável
- [ ] Entry point claro e documentado no README
- [ ] Arquivos legados substituídos foram removidos
- [ ] Cada endpoint está numa linha da seção 3.1, com a credencial correspondente; troca de senha e de `role` exigem dono/admin
- [ ] Nenhuma rota executa SQL, comando ou código recebido no request (seção 3.4): a rota responde 404 e nada do suporte dela restou no código
- [ ] Cada ação da recomendação de cada CRITICAL e HIGH foi aplicada por inteiro, sem versão reduzida (ver "Conferência das recomendações" no SKILL.md)
- [ ] Nenhum `DELETE` deixa órfãos (seção 3.2), inclusive em tabelas que referenciam por coluna `<x>_id` sem FK e com criações simultâneas (FKs impostas pelo banco, sem 500)
- [ ] Simulações de segurança só rodam com configuração explícita de desenvolvimento (seção 3.3)
- [ ] Inteiros do cliente (ids, quantidades) limitados ao tamanho da coluna (SQLite: 64 bits) → 404/400, nunca 500; números de ponto flutuante finitos (rejeite `NaN`/`Infinity`); campos de texto não aceitam objeto/lista
- [ ] O error handler preserva os 4xx do framework (404, 405, 413, 415, JSON malformado) em vez de transformá-los em 500, no formato e no idioma da API
- [ ] Entrada hostil da seção 3.5: números com mínimo e máximo, nenhuma resposta com `Infinity`/`NaN`, JSON profundo → 400, corpo grande → 413
- [ ] Nenhum dado protegido sai por outra rota (estatísticas, contadores, health), direto ou derivado
- [ ] Banco criado pelo código original continua autenticando (seção 3.6)
- [ ] `.env.example` não liga simulação nem seed com senha conhecida
- [ ] Se o `.env.example` manda copiar para `.env`, a config carrega o `.env` (ex.: `python-dotenv`); senão, o README diz como exportar as variáveis
- [ ] Efeitos colaterais externos (e-mail, webhook) têm timeout, usam a API correta da linguagem (ex.: `EmailMessage`, nunca cabeçalho montado à mão) e não derrubam a requisição
- [ ] Nenhum código morto novo (métodos, serviços ou dependências sem uso)
- [ ] `.env.example` sem segredo utilizável; seed de usuários desligado por padrão; bind padrão local
- [ ] Tente o impacto por **caminhos alternativos**: token forjado com a chave do `.env.example`, `ADMIN_TOKEN` de exemplo, seed recriando admin, leitura de dados de outro usuário, troca de senha sem a senha atual
