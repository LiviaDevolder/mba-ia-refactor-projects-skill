# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, em arquitetura MVC. Foi a entrada do desafio `refactor-arch`.

## Como rodar

Requer Node.js 20.12 ou superior.

```bash
npm install
cp .env.example .env
npm start
```

A aplicação sobe em `http://localhost:3000`. Com o `.env` de exemplo, o banco SQLite fica em memória, os dados de exemplo são carregados no boot e o pagamento é simulado (cartões iniciados por 4 são aprovados).

Sem o `.env`, a aplicação sobe sem dados de exemplo, o checkout responde 503 e as rotas administrativas negam acesso.

## Endpoints

| Método e path | Acesso |
|---|---|
| `POST /api/checkout` | Público. Se o e-mail já tem conta, `pwd` precisa ser a senha dela |
| `GET /api/admin/financial-report` | Admin |
| `DELETE /api/users/:id` | Admin. Exclusão lógica: matrículas e pagamentos são preservados |

As rotas de admin exigem o valor de `ADMIN_TOKEN` no header `X-Admin-Token` ou `Authorization: Bearer <token>`. O `.env.example` traz a variável vazia e o comando para gerar um valor.

Exemplos de requisições estão em `api.http`.

## Estrutura

```
src/
├── server.js       # entry point
├── app.js          # composition root (cria e injeta as dependências)
├── config/         # leitura das variáveis de ambiente
├── database/       # conexão, schema e seed
├── models/         # acesso a dados
├── controllers/    # regras de negócio
├── services/       # hash de senha e gateway de pagamento
├── routes/         # camada HTTP (View)
├── middlewares/    # autenticação de admin e error handler
└── utils/          # validação, erros, constantes, logger
```
