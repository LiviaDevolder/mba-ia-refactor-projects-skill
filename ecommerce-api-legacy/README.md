# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, organizada em MVC.

## Como rodar

Requer Node.js 22.9 ou superior (`npm start` usa `--env-file-if-exists=.env`).

```bash
npm install
cp .env.example .env
npm start
```

A aplicação sobe em `http://localhost:3000` (ou na porta de `PORT`). O banco SQLite é em memória e recebe os dados de exemplo a cada boot (usuário `leonan@fullcycle.com.br`, senha `123`).

### Configuração

| Variável | Uso |
|---|---|
| `PORT` / `HOST` | Porta (padrão 3000) e interface de escuta |
| `ADMIN_TOKEN` | Exigido por `GET /api/admin/financial-report` e `DELETE /api/users/:id` via header `X-Admin-Token` ou `Authorization: Bearer`. Sem valor configurado, essas rotas respondem 403 |
| `PAYMENT_GATEWAY` | `simulated` aprova cartões iniciados por `4` (somente desenvolvimento). Sem valor, o checkout falha fechado com 503 |
| `PAYMENT_GATEWAY_KEY` | Chave do gateway real (nunca versionar) |
| `LOG_LEVEL` | `debug`, `info`, `warn` ou `error` |

## Estrutura

```
src/
├── server.js        # entry point: lê a config e sobe o servidor
├── app.js           # composition root: banco, models, services, controllers, rotas
├── config/          # variáveis de ambiente
├── database/        # conexão (wrapper Promise + transações) e schema/seed
├── models/          # acesso a dados por entidade
├── services/        # hash de senha, gateway de pagamento, logger
├── controllers/     # regras de negócio (checkout, relatório, usuários)
├── routes/          # camada HTTP (express.Router)
├── middlewares/     # auth de admin, error handler, asyncHandler
└── utils/           # erros de domínio, validações, constantes
```

Exemplos de requisições estão em `api.http`.
