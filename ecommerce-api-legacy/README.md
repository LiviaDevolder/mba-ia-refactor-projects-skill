# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express, organizada em MVC.

## Como rodar

```bash
npm install
```

Em desenvolvimento, com pagamento simulado (cartões iniciados em `4` são aprovados), usuário de exemplo e um token de admin gerado na hora:

```bash
export ADMIN_TOKEN=$(node -e "console.log(require('crypto').randomBytes(32).toString('hex'))")
PAYMENT_GATEWAY=simulated SEED_DATABASE=true npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória: os cursos são criados a cada boot.

| Variável | Padrão | Efeito |
|---|---|---|
| `HOST` | `127.0.0.1` | Interface de escuta |
| `PORT` | `3000` | Porta |
| `ADMIN_TOKEN` | vazio | Credencial das rotas administrativas; vazio nega todo acesso |
| `PAYMENT_GATEWAY` | vazio | `simulated` liga o gateway de desenvolvimento; vazio faz o checkout responder 503 |
| `PAYMENT_GATEWAY_KEY` | vazio | Reservada para um gateway real (ainda não há integração) |
| `SEED_DATABASE` | `false` | `true` cria o usuário de exemplo, matrícula e pagamento |

## Rotas

| Rota | Acesso |
|---|---|
| `POST /api/checkout` | Público. E-mail novo cria a conta (`pwd` obrigatório); e-mail existente exige a senha da conta (após 5 erros do mesmo endereço, 429 por 15 minutos) |
| `GET /api/admin/financial-report` | `X-Admin-Token` ou `Authorization: Bearer` |
| `DELETE /api/users/:id` | Idem. Desativa a conta e preserva o histórico |

Exemplos de requisições estão em `api.http`.

## Estrutura

`src/routes` (HTTP) → `src/controllers` (casos de uso) → `src/models` (SQL) e `src/services` (pagamento, senha). A composição fica em `src/app.js` e o boot em `src/server.js`.
