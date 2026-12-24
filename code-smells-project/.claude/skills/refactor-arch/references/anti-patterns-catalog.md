# Catálogo de Anti-patterns (Fase 2)

Cada entrada tem: **ID**, **severidade padrão**, **sinais de detecção** (objetivos, buscáveis), **por que importa** e a **transformação** do playbook (`P-xx`).

## Escala de severidade (MVC + SOLID)

- **CRITICAL** — falha grave de segurança ou arquitetura: expõe dados sensíveis (credenciais hardcoded, SQL Injection), permite ação destrutiva sem controle, ou viola completamente a separação de responsabilidades (God Class com banco + regra + roteamento).
- **HIGH** — forte violação de MVC/SOLID que dificulta muito manutenção e testes: regra de negócio pesada em controllers/rotas, acoplamento forte sem injeção de dependência, estado global mutável, integridade de dados comprometida.
- **MEDIUM** — padronização, duplicação, performance moderada: N+1, validação ausente/duplicada, error handling inconsistente, APIs deprecated, callback hell.
- **LOW** — legibilidade: nomes ruins, magic numbers, prints como log, imports não usados.

Regra de ajuste: suba um nível se o problema estiver em caminho de autenticação/pagamento ou exposto sem autenticação; desça um nível se estiver só em script auxiliar (ex.: seed) e não for alcançável pela API. Sempre justifique o ajuste na descrição.

## Resumo

| ID | Anti-pattern | Severidade padrão | Playbook |
|---|---|---|---|
| AP-01 | Credenciais / segredos hardcoded | CRITICAL | P-01 |
| AP-02 | SQL Injection (SQL montado por concatenação/interpolação) | CRITICAL | P-02 |
| AP-03 | God Class / God File | CRITICAL | P-03 |
| AP-04 | Endpoint administrativo/destrutivo sem autenticação | CRITICAL | P-13 |
| AP-05 | Armazenamento inseguro de senha (texto puro, MD5/SHA1, "hash" caseiro) | CRITICAL | P-05 |
| AP-06 | Exposição de dados sensíveis em respostas ou logs | HIGH | P-06 |
| AP-07 | Regra de negócio em rotas/controllers (Fat Controller) | HIGH | P-04 |
| AP-08 | Estado global mutável / singleton de conexão em módulo | HIGH | P-16 |
| AP-09 | Acoplamento forte sem injeção de dependência | HIGH | P-04 |
| AP-10 | Escrita multi-etapa sem transação / integridade referencial quebrada | HIGH | P-14 |
| AP-11 | Autenticação falsa ou ausente (token fake, sem verificação) | HIGH | P-13 |
| AP-12 | Configuração insegura de execução (debug ligado, CORS aberto, bind 0.0.0.0 fixo) | HIGH | P-01 |
| AP-13 | Queries N+1 | MEDIUM | P-08 |
| AP-14 | Validação de entrada ausente, incompleta ou duplicada | MEDIUM | P-10 |
| AP-15 | Error handling inconsistente (bare except, `str(e)` para o cliente, sem handler central) | MEDIUM | P-07 |
| AP-16 | Uso de APIs deprecated / obsoletas | MEDIUM | P-11 |
| AP-17 | Callback hell / pirâmide de callbacks | MEDIUM | P-09 |
| AP-18 | Duplicação de código (mesma regra copiada em N lugares) | MEDIUM | P-12 |
| AP-19 | Magic numbers / strings soltos | LOW | P-12 |
| AP-20 | Nomenclatura ruim (variáveis de 1–3 letras, nomes enganosos) | LOW | P-15 |
| AP-21 | `print`/`console.log` como mecanismo de log | LOW | P-15 |
| AP-22 | Imports não usados / código morto | LOW | P-15 |

---

## AP-01 — Credenciais / segredos hardcoded · CRITICAL

**Sinais de detecção**
- `grep -rn -i -E "(secret|password|passwd|pass|pwd|api_?key|token|private_?key|gateway_?key|smtp)[\"']?\s*[:=]\s*[\"'][^\"']+[\"']"`
- `app.config['SECRET_KEY'] = '...'`; objetos `config = { dbPass: '...', paymentGatewayKey: 'pk_live_...' }`
- Prefixos de chave reais: `pk_live_`, `sk_live_`, `AKIA`, `ghp_`, `xox[bp]-`
- Segredo **retornado por endpoint** (ex.: `"secret_key": ...` num `/health`) → continua CRITICAL e também vale AP-06.

**Por que importa**: qualquer pessoa com acesso ao repositório (ou à resposta) obtém o segredo; rotação exige deploy.

## AP-02 — SQL Injection · CRITICAL

**Sinais de detecção**
- Python: `execute("... " + var)`, `execute(f"... {var}")`, `execute("..." % var)`, `"... WHERE x = '" + valor + "'"`
- JS: `` db.run(`... ${var}`) ``, `"... " + req.body.x`
- Qualquer `LIKE '%" + termo + "%'` montado por concatenação
- Endpoint que executa SQL arbitrário vindo do request (`cursor.execute(dados["sql"])`) → AP-02 **e** AP-04. Recomendação obrigatória nos dois: **remover a rota** (P-13, `mvc-guidelines.md` §3.4); autenticar ou limitar a `SELECT` não basta. O mesmo vale para `eval`/`exec`/shell com dado do request.

**Não é finding**: placeholders (`?`, `%s`, `:nome`, `$1`) com parâmetros separados; métodos do ORM (`filter`, `like(f'%{q}%')` do SQLAlchemy é parametrizado).

## AP-03 — God Class / God File · CRITICAL

**Sinais de detecção**
- Um arquivo/classe que contém **3 ou mais** destas responsabilidades: conexão/criação de schema, seed de dados, definição de rotas, regra de negócio, acesso a dados, formatação de resposta, configuração.
- Um arquivo de "models" que contém regra de negócio e SQL de **vários domínios** (ex.: produtos + usuários + pedidos + relatórios).
- Classe com método `setupRoutes(app)` + `initDb()` + lógica de pagamento.
- Arquivo > ~300 linhas misturando domínios.

## AP-04 — Endpoint administrativo/destrutivo sem autenticação · CRITICAL

**Sinais de detecção**
- Rotas `/admin/*`, `reset`, `query`, `DELETE` sem nenhum decorator/middleware de auth.
- Handler que apaga tabelas inteiras (`DELETE FROM x` sem `WHERE`) ou executa SQL recebido.
- Relatórios financeiros/administrativos acessíveis publicamente.
- Estatísticas, contadores ou health check públicos que repetem números de um dado que deveria ser protegido.
- Rota pública que altera senha, e-mail, `role`/`tipo`/`active` de **qualquer** usuário (ex.: `PUT /users/<id>` sem auth), ou cadastro que aceita `role` do body (auto-promoção a admin).
- Escrita em nome de outro usuário só com o id no body (ex.: `usuario_id`) ou alteração de recursos de terceiros sem checar o dono.

## AP-05 — Armazenamento inseguro de senha · CRITICAL

**Sinais de detecção**
- Senha gravada como veio (`INSERT ... senha ...` com o valor do request; seeds com senha em texto).
- Login comparando senha em SQL (`WHERE email = ... AND senha = ...`).
- `hashlib.md5(`, `hashlib.sha1(`, `crypto.createHash('md5'|'sha1')` aplicados a senha.
- "Hash" caseiro: base64, loops de substring, sem salt (ex.: função `badCrypto`).

## AP-06 — Exposição de dados sensíveis · HIGH

**Sinais de detecção**
- Serialização que inclui `password`/`senha`/`pass` (`to_dict()` com password; `SELECT *` de usuários devolvido direto).
- Log de dados sensíveis: número de cartão, senha, chave de API em `print`/`console.log`.
- Endpoint de health/debug devolvendo `secret_key`, caminho do banco, flag de debug.
- Mensagem de erro com `str(e)` / stack trace devolvida ao cliente (também AP-15).

Suba para CRITICAL se o dado for segredo de infraestrutura ou dado de pagamento.

## AP-07 — Regra de negócio em rotas/controllers (Fat Controller) · HIGH

**Sinais de detecção**
- Handler HTTP com > ~30 linhas que faz validação + consulta + cálculo + formatação.
- Cálculos de domínio dentro da rota (ex.: "atrasada se `due_date < now` e status não final", descontos por faixa de faturamento, decisão de pagamento por prefixo de cartão).
- Rotas consultando o ORM/SQL diretamente (`Task.query...`, `db.run(...)` dentro de `app.post`).
- Efeitos colaterais de negócio na camada HTTP (enviar e-mail/SMS/push no controller).

## AP-08 — Estado global mutável · HIGH

**Sinais de detecção**
- Python: `global` dentro de função; conexão de banco em variável de módulo (`db_connection = None` + `global db_connection`); `sqlite3.connect(..., check_same_thread=False)` compartilhado entre threads.
- JS: `let cache = {}` / `let totalRevenue = 0` exportados e mutados por vários módulos.
- Listas em memória usadas como "banco" em instância de serviço (`self.notifications = []`).

## AP-09 — Acoplamento forte sem injeção de dependência · HIGH

**Sinais de detecção**
- Classes/funções que instanciam suas dependências concretas internamente (`new sqlite3.Database()` no construtor, `smtplib.SMTP(...)` dentro do método de negócio).
- Rotas importando models/ORM diretamente em vez de um controller/serviço.
- Impossível substituir o banco/serviço externo em teste sem monkeypatch.

## AP-10 — Escrita multi-etapa sem transação / integridade quebrada · HIGH

**Sinais de detecção**
- Sequência de `INSERT`/`UPDATE` relacionados (pedido + itens + baixa de estoque; matrícula + pagamento + log) sem `BEGIN/COMMIT/ROLLBACK`.
- `return` de erro no meio de um loop de escrita deixando dados parciais.
- `DELETE` de entidade pai sem tratar filhos (matrículas/pagamentos órfãos) ou sem `ON DELETE` / cascade. Procure também colunas `<entidade>_id` em **outras** tabelas sem FK declarada (ex.: `itens_pedido.produto_id` ao apagar produto).
- Verificação de estoque e baixa de estoque em passos separados sem transação (race condition).

## AP-11 — Autenticação falsa ou ausente · HIGH

**Sinais de detecção**
- Token fixo/previsível: `'fake-jwt-token-' + id`, token = id do usuário.
- Endpoints que deveriam exigir usuário autenticado sem nenhuma verificação.
- Pagamento "aprovado" por regra trivial (ex.: cartão começando com "4") em código de produção, sem gateway abstraído.

## AP-12 — Configuração insegura de execução · HIGH

**Sinais de detecção**
- `app.run(debug=True)`, `app.config['DEBUG'] = True` (Werkzeug debugger = execução remota de código se exposto).
- `host='0.0.0.0'` fixo no código; porta fixa sem leitura de ambiente.
- `CORS(app)` sem origens restritas; `Access-Control-Allow-Origin: *` com credenciais.
- Ambiente declarado "producao" no código com debug ligado.

## AP-13 — Queries N+1 · MEDIUM

**Sinais de detecção**
- `for row in rows:` contendo `execute(`/`.query.get(`/`.filter_by(` /`db.get(`.
- Cursores aninhados (`cursor2`, `cursor3`) dentro de loops.
- Contagens por item em loop (`Task.query.filter_by(category_id=c.id).count()` para cada categoria).
- Em JS: `forEach` com `db.get`/`db.all` dentro.
- Múltiplas consultas `COUNT(*)` separadas que poderiam ser um `GROUP BY`.

## AP-14 — Validação de entrada ausente/duplicada · MEDIUM

**Sinais de detecção**
- `request.get_json()` usado sem checar `None` antes de `.get(...)` (quebra com 500 em body vazio).
- Tipos não validados (`priority < 1` com string → `TypeError` → 500).
- Mesmas regras de validação copiadas em create/update (listas de status válidos repetidas).
- Campos obrigatórios checados só parcialmente; e-mail/cor sem validação de formato.
- Helpers de validação existentes mas **não usados** pelas rotas.

## AP-15 — Error handling inconsistente · MEDIUM

**Sinais de detecção**
- `except:` (bare) ou `except Exception as e: return jsonify({"erro": str(e)}), 500` repetido em cada handler.
- Callbacks que ignoram `err` (`(err, rows) => { rows.length ... }`).
- Erros devolvidos como texto puro em uns endpoints e JSON em outros.
- Ausência de `@app.errorhandler` / middleware `(err, req, res, next)` central.
- Funções de model retornando `{"erro": ...}` em vez de lançar exceção de domínio.

## AP-16 — APIs deprecated / obsoletas · MEDIUM

Verifique o uso de APIs marcadas como deprecated **na versão detectada** e recomende o equivalente moderno.

| Ecossistema | Deprecated | Equivalente moderno |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()` / `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)` / `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy 2.x / Flask-SQLAlchemy 3.x | `Model.query.get(id)` (legacy `Query.get`) | `db.session.get(Model, id)` |
| SQLAlchemy 2.x | `Model.query.filter(...)` (API Query legada) | `db.session.execute(db.select(Model).where(...)).scalars()` (recomendado; `query` ainda funciona) |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder` | lógica em `create_app()` / `app.json` provider |
| Python *(idioma antigo, não deprecated)* | `type(x) == list` | `isinstance(x, list)` |
| Node.js | `new Buffer(...)` | `Buffer.from(...)` / `Buffer.alloc(...)` |
| Node.js | `url.parse()` | `new URL()` |
| Express 4 → 5 | `res.send(status)`, `req.param()`, `app.del()` | `res.sendStatus()`, `req.params/query/body`, `app.delete()` |
| Express | `body-parser` separado | `express.json()` / `express.urlencoded()` |
| Node.js *(idioma antigo, não deprecated)* | APIs só de callback (`sqlite3` callbacks aninhados) | `util.promisify` / wrapper async-await |
| JS *(idioma antigo, não deprecated)* | `var` | `const` / `let` |

No relatório, diga se a API é de fato deprecated/legada na versão usada ou só um idioma antigo; não apresente um idioma antigo como deprecated.

**Sinais de detecção**: `grep -rn -E "utcnow\(|\.query\.get\(|new Buffer\(|url\.parse\(|before_first_request|req\.param\("`. Se houver `DeprecationWarning` no boot/seed, cite-o como evidência.

## AP-17 — Callback hell · MEDIUM

**Sinais de detecção**
- ≥ 3 níveis de callbacks aninhados (`db.get(..., (err, x) => { db.run(..., function(err) { db.run(... `).
- Contadores manuais de pendência (`pending--; if (pending === 0) res.json(...)`) para sincronizar callbacks.
- `const self = this` para escapar de `function(){}` em callback.

## AP-18 — Duplicação de código · MEDIUM

**Sinais de detecção**
- Mesmo bloco (≥ 5 linhas) em 2+ lugares: mapeamento row→dict repetido, cálculo de "overdue" copiado em várias rotas, listas de status válidos repetidas.
- Funções quase idênticas (`get_pedidos_usuario` vs `get_todos_pedidos`).
- Método de model (`is_overdue`, `to_dict`) existente mas lógica reescrita à mão nas rotas.

## AP-19 — Magic numbers / strings · LOW

**Sinais de detecção**
- Literais de regra de negócio no meio da lógica: faixas `10000`/`5000`/`1000` e percentuais `0.1`/`0.05`, limites `200`, `3`, `4`, prioridades `1..5`, status `'pendente'`, `'PAID'`.
- Portas e caminhos repetidos (`5000`, `'loja.db'`).

## AP-20 — Nomenclatura ruim · LOW

**Sinais de detecção**
- Variáveis de 1–3 letras fora de loops triviais (`u`, `e`, `p`, `cc`, `cid`, `t`, `c`).
- Campos de API crípticos (`usr`, `eml`, `pwd`, `c_id`) — **corrigir só internamente**; o contrato externo é preservado.
- Nomes enganosos (`badCrypto`, `AppManager`, `utils` que guarda config).
- Mistura de idiomas sem critério (pt/en) dentro do mesmo módulo.

## AP-21 — print/console.log como log · LOW

**Sinais de detecção**: `print(` / `console.log(` em código de aplicação (fora de scripts CLI como seed).

## AP-22 — Imports não usados / código morto · LOW

**Sinais de detecção**
- Python: `import os, sys, json, time` sem uso; `import sqlite3` sem uso.
- JS: valores importados/exportados e nunca usados (`totalRevenue`), parâmetros ignorados.
- Funções utilitárias nunca chamadas.

---

## Procedimento de varredura recomendado

1. **Objetivos (grep)**: AP-01, AP-02, AP-05, AP-12, AP-16, AP-19, AP-21, AP-22.
2. **Estruturais (leitura)**: AP-03, AP-07, AP-08, AP-09, AP-10, AP-11, AP-13, AP-17, AP-18.
3. **Por endpoint (inventário da Fase 1)**: AP-04, AP-06, AP-14, AP-15.
4. Confirme cada linha com leitura numerada antes de registrar.
