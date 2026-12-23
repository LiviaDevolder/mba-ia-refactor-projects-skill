# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: preencha SECRET_KEY e ADMIN_TOKEN
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000` (no macOS, se a porta estiver ocupada pelo AirPlay, use `PORT=5001 python app.py`).

O `seed.py` **apaga os dados existentes** e recria usuários, categorias e tasks de exemplo no banco SQLite (`instance/tasks.db`). As senhas de exemplo são públicas: use-o só em desenvolvimento. A aplicação nunca executa o seed sozinha.

As opções de configuração estão descritas em [.env.example](.env.example).

## Autenticação

`POST /login` devolve um `token` assinado, com validade de 1 hora por padrão. Envie-o como `Authorization: Bearer <token>`. O `ADMIN_TOKEN`, quando configurado, vale como credencial de admin no header `X-Admin-Token`.

```bash
curl -X POST http://localhost:5000/login -H 'Content-Type: application/json' \
  -d '{"email": "joao@email.com", "password": "1234"}'
```

| Endpoint | Quem pode |
|---|---|
| `GET /`, `GET /health`, `POST /login` | Todos |
| `GET /tasks/stats`, `/categories` | Todos (só totais e categorias) |
| `GET /tasks`, `/tasks/<id>`, `/tasks/search` | Usuário autenticado, só as próprias tasks; admin, todas |
| `POST /users` | Todos; `role` diferente de `user` só por admin |
| `POST /tasks` | Usuário autenticado, para si mesmo; admin, para qualquer um |
| `PUT` e `DELETE /tasks/<id>` | Dono da task ou admin |
| `GET`, `PUT` e `DELETE /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` | O próprio usuário ou admin |
| `GET /users`, `GET /reports/summary` | Admin |
| `POST /categories`, `PUT` e `DELETE /categories/<id>` | Admin |

Em `PUT /users/<id>`, `role` e `active` só podem ser enviados por admin, e quem não é admin precisa mandar `current_password` para trocar a senha. Trocar a senha invalida os tokens já emitidos.

Bancos criados antes desta versão guardam senhas em MD5, que não são mais aceitas: rode o seed de novo ou redefina as senhas com o `ADMIN_TOKEN`.

## Estrutura

```
app.py          composition root (create_app) e entry point
config/         configuração lida do ambiente
models/         entidades e consultas
controllers/    regras de negócio por domínio
routes/         camada HTTP (blueprints)
middlewares/    autenticação e tratamento de erros
services/       emissão e validação de tokens
utils/          constantes, validadores, exceções e helpers
```
