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

**Preserve sempre**
- Paths, métodos HTTP, nomes de campos de request (mesmo os ruins, ex.: `usr`, `eml`, `c_id` — renomeie só as variáveis internas).
- Shape do JSON de sucesso e status codes de sucesso (200/201).
- Mensagens de erro de validação já existentes e seus status (400/404/409).
- Formato de resposta de erro de cada projeto (ex.: `{"erro": ...}` vs `{"error": ...}`) — o error handler central deve produzir o **mesmo formato** que o projeto já usava.
- Dados de seed e credenciais de exemplo (o login com as credenciais de seed deve continuar funcionando).
- Porta padrão (lida da config com default igual à original).

**Mudanças permitidas (segurança/correção)**
| Situação | Comportamento novo |
|---|---|
| Campo sensível na resposta (`senha`, `password`, hash, `secret_key`, `db_path`) | Campo removido da resposta |
| Endpoint administrativo/destrutivo (`/admin/*`, reset, SQL arbitrário, relatórios administrativos) | Mesmo path/método, protegido por `require_admin` (token `ADMIN_TOKEN` da config via header `X-Admin-Token` / `Authorization: Bearer`). Sem token → 401; token errado → 403. Endpoint de SQL arbitrário aceita só um único `SELECT` (escritas → 400) |
| Senha em texto puro / MD5 | Hash forte (Werkzeug `generate_password_hash` / `crypto.scrypt`); seeds gravam hash da mesma senha de exemplo |
| Erro interno | 500 com mensagem genérica no formato do projeto, detalhe só no log |
| Entrada inválida que antes gerava 500 (ex.: body vazio, tipo errado) | 400 com mensagem de validação |
| Entrada inválida que antes era aceita e gravava dado incoerente (ex.: quantidade negativa, e-mail duplicado, atualização de id inexistente) | 400/404/409, desde que cada caso seja listado em "Contract changes" |
| Token falso (`fake-jwt-token-<id>`) | Token assinado (itsdangerous/JWT/HMAC) no **mesmo campo** da resposta |
| Exclusão que deixava órfãos | Exclusão em cascata dentro de transação |
| Debug ligado / bind fixo | Lidos da config (`DEBUG=false` por padrão, `HOST`, `PORT`) |

Não adicione autenticação a endpoints públicos de negócio que não eram administrativos (isso quebraria clientes); registre como recomendação no relatório.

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
