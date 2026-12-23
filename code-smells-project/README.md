# code-smells-project

API de E-commerce em Python/Flask, organizada em MVC.

## Como rodar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
SEED_DATABASE=true python app.py   # com os dados de exemplo, só em desenvolvimento
```

A aplicação sobe em `http://localhost:5000` e cria o banco SQLite (`loja.db`) no primeiro boot. No macOS, a porta 5000 costuma estar ocupada pelo AirPlay; use outra com `PORT=5001 python app.py`.

Todas as variáveis estão descritas em [.env.example](.env.example). Sem `.env`, a aplicação sobe com o banco vazio, sem CORS e sem `ADMIN_TOKEN`.

### Dados de exemplo

`SEED_DATABASE=true` cria 10 produtos e três usuários de desenvolvimento em tabelas vazias:

| E-mail | Senha | Tipo |
|---|---|---|
| `admin@loja.com` | `admin123` | admin |
| `joao@email.com` | `123456` | cliente |
| `maria@email.com` | `senha123` | cliente |

Não use `SEED_DATABASE=true` em produção.

### Bancos criados pela versão anterior

No primeiro boot, as senhas em texto puro são convertidas para hash. Senhas que já são hash ficam como estão. Se dois e-mails só diferem por maiúsculas, vale a conta mais antiga, e a outra é registrada no log. As chaves estrangeiras e a unicidade de e-mail no schema só existem em bancos novos.

## Autenticação

`POST /login` devolve um `token`. Envie-o em `Authorization: Bearer <token>`. As rotas de admin aceitam o token de um usuário `admin` ou o `ADMIN_TOKEN`, no header `X-Admin-Token`.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`, `POST /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `POST /pedidos`, `GET /pedidos/usuario/<id>` |
| Admin | `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` |

Sem credencial, a resposta é 401. Com credencial sem permissão, 403.

## Estrutura

```
app.py                  entry point
src/
├── app.py              composition root (create_app)
├── config/             leitura do ambiente
├── database.py         conexão por request, transação, schema e dados de exemplo
├── models/             acesso a dados por domínio
├── controllers/        regras de negócio, sem Flask
├── services/           notificações e tokens
├── views/              rotas HTTP (Blueprints)
├── middlewares/        autenticação e error handler
└── utils/              constantes, exceções e validadores
```
