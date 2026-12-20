# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, refatorada para MVC pela skill `refactor-arch`.

## Como rodar

```bash
npm install
cp .env.example .env   # ajuste ADMIN_TOKEN
npm start
```

A aplicação sobe em `http://localhost:3000` (ou na porta de `PORT`). O banco SQLite é em memória por padrão (`DB_PATH`) e carrega os seeds automaticamente no boot. Requer Node.js >= 20.12 (o `.env` é lido com `process.loadEnvFile`).

## Endpoints

| Método | Path | Auth |
|---|---|---|
| POST | `/api/checkout` | pública |
| GET | `/api/admin/financial-report` | `X-Admin-Token: <ADMIN_TOKEN>` |
| DELETE | `/api/users/:id` | `X-Admin-Token: <ADMIN_TOKEN>` (remove também matrículas e pagamentos do usuário) |

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
├── server.js        # entry point (listen)
├── app.js           # composition root (injeção de dependências)
├── config/          # variáveis de ambiente
├── database/        # conexão (wrapper Promise + transações) e schema/seed
├── models/          # acesso a dados por entidade
├── services/        # gateway de pagamento (sandbox) e hash de senha
├── controllers/     # casos de uso (checkout, relatório, usuários)
├── routes/          # camada HTTP (express.Router)
├── middlewares/     # auth de admin e error handler central
└── utils/           # erros, validadores, constantes, logger
```
