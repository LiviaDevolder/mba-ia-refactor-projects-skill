# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`. Organizada em MVC.

## Como rodar

```bash
pip install -r requirements.txt
SEED_DATABASE=true python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O `seed.py` **apaga** os dados e recria usuários, categorias e tasks de exemplo; só roda com `SEED_DATABASE=true`. Variáveis de configuração: ver `.env.example` (copie para `.env`).

## Autenticação

`POST /login` devolve um token assinado no campo `token`. Envie-o em `Authorization: Bearer <token>`. O `ADMIN_TOKEN` (header `X-Admin-Token` ou `Bearer`) dá acesso de admin.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `POST /login`, `POST /users`, `GET /categories` (`task_count` só para admin) |
| Dono ou admin | `/tasks*` (usuário comum vê só as próprias), `GET`/`PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| Só admin | `GET /users`, `DELETE /users/<id>`, `GET /reports/summary`, escritas em `/categories` |

Para trocar a própria senha envie também `current_password`.

## Estrutura

```
app.py            entry point
app_factory.py    composition root (create_app)
config/           configuração por ambiente
models/           entidades
controllers/      regras de negócio e acesso a dados
routes/           camada HTTP
middlewares/      autenticação e erros
services/         e-mail
utils/            constantes, validadores, erros
```
