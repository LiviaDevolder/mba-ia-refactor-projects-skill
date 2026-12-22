#!/usr/bin/env bash
# scan_signals.sh — varre o código-fonte atrás dos sinais OBJETIVOS do catálogo de anti-patterns.
# Uso: bash scan_signals.sh [diretório-do-projeto] [--strict]
#   Sem --strict: só lista as ocorrências (Fase 2: ponto de partida, cada linha ainda precisa ser confirmada lendo o código).
#   Com --strict: sai com código 1 se restar algum sinal de AP-01, AP-02, AP-05 ou AP-12 (Fase 3: re-scan após a refatoração).
# Os sinais são heurísticos: um acerto é uma linha para inspecionar, não um finding confirmado.
# Falso positivo legítimo (ex.: SQL montado só com placeholders, senha de exemplo do seed): marque a linha com um
# comentário "scan-ok: <motivo>" (# em Python, // em JS). A linha sai da contagem, mas é listada à parte para revisão.
# O total soma sinais, não linhas: a mesma linha pode contar em mais de um anti-pattern (ex.: .query.get( em AP-13 e AP-16).
set -u

dir="."
strict=0
for arg in "$@"; do
  case "$arg" in
    --strict) strict=1 ;;
    *) dir="$arg" ;;
  esac
done

files=$(find "$dir" -type f \( -name '*.py' -o -name '*.js' -o -name '*.mjs' -o -name '*.cjs' -o -name '*.ts' \
  -o -name '*.go' -o -name '*.java' -o -name '*.rb' -o -name '*.php' -o -name '*.cs' \) \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/venv/*' -not -path '*/__pycache__/*' \
  -not -path '*/.git/*' -not -path '*/.claude/*' -not -path '*/dist/*' -not -path '*/build/*' | sort)

if [ -z "$files" ]; then
  echo "Nenhum arquivo-fonte encontrado em $dir"
  exit 0
fi

blocking=0
justified=""
total=0

scan() {  # scan <ID> <rótulo> <bloqueante 0/1> <grep -E pattern> [-i]
  local id="$1" label="$2" block="$3" pattern="$4" flags="-nE"
  [ "${5:-}" = "-i" ] && flags="-niE"
  # -0: caminhos com espaço; -H: sempre imprime o nome do arquivo, mesmo quando só há um
  # shellcheck disable=SC2086
  local raw hits ok
  raw=$(printf '%s\n' "$files" | tr '\n' '\0' | xargs -0 grep -H $flags -- "$pattern" 2>/dev/null | grep -vE '^[^:]+:[0-9]+:[[:space:]]*(#|//)' )
  hits=$(echo "$raw" | grep -v 'scan-ok:' | grep -v '^$')
  ok=$(echo "$raw" | grep 'scan-ok:')
  if [ -n "$ok" ]; then
    justified="${justified}== [$id] justificado com scan-ok
$(echo "$ok" | sed 's/^/   /' | cut -c1-200)
"
  fi
  if [ -n "$hits" ]; then
    local n
    n=$(echo "$hits" | wc -l | tr -d ' ')
    total=$((total + n))
    [ "$block" = "1" ] && blocking=$((blocking + n))
    echo "== [$id] $label ($n)"
    echo "$hits" | sed 's/^/   /' | cut -c1-200
  fi
}

# AP-01 — segredo literal atribuído (exclui leitura de env)
scan AP-01 "Credencial/segredo literal" 1 \
  "(secret|passw(or)?d|senha|pass|pwd|api_?key|token|gateway_?key|private_?key)[a-zA-Z_]*[]\"']*[[:space:]]*[:=][[:space:]]*[\"'][^\"'[:space:]]{4,}[\"']|pk_live_|sk_live_|AKIA[0-9A-Z]{12}" -i
# AP-02 — SQL montado por concatenação/interpolação
scan AP-02 "SQL concatenado/interpolado" 1 \
  "(SELECT|INSERT|UPDATE|DELETE)[^\"'\`]*[\"'][[:space:]]*\+|\+[[:space:]]*[\"'][^\"']*(WHERE|AND|OR|VALUES|SET|LIKE)[[:space:]]|f[\"'][^\"']*(SELECT|INSERT|UPDATE|DELETE)[^\"']*\{|\`[^\`]*(SELECT|INSERT|UPDATE|DELETE)[^\`]*\\$\{|execute\([^,)]*%[[:space:]]" -i
# AP-02/AP-04 — SQL recebido do cliente (a rota deve ser removida, não protegida)
scan AP-02 "SQL recebido do request" 1 \
  "(get\(|\[)[[:space:]]*[\"']sql[\"']|(body|payload|params|args|dados|data)\.sql([^a-zA-Z0-9_]|$)" -i
# AP-05 — hash fraco de senha
scan AP-05 "Hash fraco (MD5/SHA1/base64)" 1 \
  "hashlib\.(md5|sha1)\(|createHash\([\"'](md5|sha1)[\"']\)|toString\([\"']base64[\"']\)"
# AP-12 — configuração insegura de execução
scan AP-12 "Debug ligado / bind fixo" 1 \
  "debug[\"']?[[:space:]]*[]=:][[:space:]]*True|DEBUG[\"']?\][[:space:]]*=[[:space:]]*True|host[[:space:]]*=[[:space:]]*[\"']0\.0\.0\.0[\"']"
# AP-08 — estado global mutável (Python)
scan AP-08 "Uso de 'global'" 0 "^[[:space:]]*global[[:space:]]"
# AP-15 — error handling
scan AP-15 "except bare / str(e) devolvido ao cliente" 0 \
  "except[[:space:]]*:|jsonify\(.*str\(e\)|\.(send|json)\(err\)|res\.status\(500\)\.(send|json)\(.*(err|e)\.message"
# AP-16 — APIs deprecated
scan AP-16 "API deprecated" 0 \
  "\.utcnow\(|\.utcfromtimestamp\(|\.query\.get\(|new Buffer\(|url\.parse\(|before_first_request|req\.param\(|app\.del\(|type\([^)]*\)[[:space:]]*==[[:space:]]*(list|dict|str|int)([^a-zA-Z_]|$)"
# AP-21 — print/console.log como log
scan AP-21 "print/console.log como log" 0 "^[[:space:]]*print\(|console\.log\("
# AP-13 — candidatos a N+1 (consulta dentro de laço: confirmar lendo o código)
scan AP-13 "Possível N+1 (cursor aninhado / query por item)" 0 \
  "cursor[2-9]|\.query\.get\(|\.forEach\([^)]*=>[^)]*db\.(get|all|run)"

if [ -n "$justified" ]; then
  echo "-- Linhas marcadas com 'scan-ok: <motivo>' (não contam; revise se o motivo é válido):"
  printf "%s" "$justified"
fi
echo "--"
echo "Total de sinais: $total (bloqueantes AP-01/02/05/12: $blocking)"
if [ "$strict" = "1" ] && [ "$blocking" -gt 0 ]; then
  echo "FALHA (--strict): ainda há sinais bloqueantes. Corrija ou justifique cada um no resumo final."
  exit 1
fi
exit 0
