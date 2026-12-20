# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC pela skill `refactor-arch`.

## Como rodar

```bash
npm install
cp .env.example .env   # opcional: valores de desenvolvimento
ADMIN_TOKEN=dev-admin-token npm start
```

A aplicação sobe em `http://localhost:3000` (ou na porta de `PORT`). O banco SQLite é em memória por padrão (`DATABASE_FILE`) e carrega os seeds automaticamente no boot.

O projeto não carrega `.env` sozinho: exporte as variáveis no shell (ex.: `set -a; . ./.env; set +a; npm start`).

### Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `DATABASE_FILE` | `:memory:` | Arquivo do SQLite |
| `PAYMENT_GATEWAY_KEY` | vazio | Chave do gateway (o gateway atual é simulado) |
| `ADMIN_TOKEN` | vazio | Token das rotas administrativas; vazio = acesso negado |
| `LOG_LEVEL` | `info` | `debug`, `info`, `warn`, `error`, `silent` |

### Rotas administrativas

`GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token: <ADMIN_TOKEN>` (ou `Authorization: Bearer <ADMIN_TOKEN>`). Sem token: 401; token inválido: 403.

## Estrutura

```
src/
├── server.js        # entry point (npm start)
├── app.js           # composition root
├── config/          # variáveis de ambiente
├── database/        # conexão (wrapper Promise + transações) e schema/seed
├── models/          # acesso a dados por entidade
├── controllers/     # regras de negócio (checkout, relatório, usuários)
├── services/        # gateway de pagamento, hash de senha, cache, logger
├── routes/          # camada HTTP (express.Router)
├── middlewares/     # auth admin, error handler, asyncHandler
└── utils/           # constantes, erros de domínio, validadores
```

Exemplos de requisições estão em `api.http`.
