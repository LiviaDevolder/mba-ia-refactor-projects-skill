# code-smells-project

API de E-commerce em Python/Flask, organizada em MVC.

## Como rodar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env   # gere SECRET_KEY e ADMIN_TOKEN (vazios no exemplo); liga SEED_DATABASE
.venv/bin/python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configure `HOST`/`PORT`; no macOS a porta 5000 costuma estar ocupada pelo AirPlay Receiver, use por exemplo `PORT=5001`). O banco SQLite (`DATABASE_PATH`, padrão `loja.db`) é criado no primeiro boot; com `SEED_DATABASE=true` (ligado no `.env.example`, desligado sem configuração) recebe produtos e usuários de exemplo; senhas são gravadas com hash (senhas em texto puro de bancos antigos são convertidas no boot).

Usuários de exemplo: `admin@loja.com` / `admin123` (admin), `joao@email.com` / `123456`, `maria@email.com` / `senha123`.

## Autenticação

- `POST /login` devolve `dados.token`. Envie `Authorization: Bearer <token>`.
- Admin: token de um usuário `admin` **ou** o `ADMIN_TOKEN` da config (`X-Admin-Token: <token>` ou `Authorization: Bearer <token>`).

| Acesso | Endpoints |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Dono ou admin | `GET /usuarios/<id>`, `POST /pedidos` (`usuario_id` do próprio usuário), `GET /pedidos/usuario/<id>` |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db`, `POST /admin/query` (um único `SELECT`, conexão somente leitura) |

Sem credencial → 401; credencial sem permissão → 403. `DELETE /produtos/<id>` desativa o produto (`ativo = 0`), preservando o histórico de pedidos.

## Estrutura

```
app.py                  entry point
src/app.py              composition root (create_app)
src/config/settings.py  configuração via ambiente
src/database.py         conexão por requisição, schema, transações
src/seed.py             dados de exemplo
src/models/             acesso a dados (SQL parametrizado)
src/controllers/        casos de uso e regras de negócio
src/services/           notificações e tokens
src/views/              Blueprints (rotas HTTP)
src/middlewares/        autenticação e error handler central
src/utils/              erros de domínio, constantes, validadores
```
