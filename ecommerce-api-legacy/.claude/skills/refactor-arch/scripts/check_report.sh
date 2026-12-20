#!/usr/bin/env bash
# check_report.sh — valida o relatório de auditoria da Fase 2 contra o template.
# Uso: bash check_report.sh <caminho-do-relatorio.md>
# Saída 0 = relatório consistente; saída 1 = lista de problemas para corrigir.
set -u

report="${1:-}"
if [ -z "$report" ] || [ ! -f "$report" ]; then
  echo "ERRO: informe o caminho de um relatório existente. Uso: bash check_report.sh <relatorio.md>"
  exit 1
fi

awk '
function rank(s) { return (s=="CRITICAL")?1:(s=="HIGH")?2:(s=="MEDIUM")?3:(s=="LOW")?4:0 }
function close_finding() {
  if (cur != "" && !has_file) { errs[++ne] = "Finding #" cur " sem linha \"File: arquivo:linha\" (com número de linha)." }
}
BEGIN { n=0; ne=0; cur=""; last_rank=0; has_summary=0; has_total=0; has_prompt=0 }
/^### #[0-9]+ \[[A-Z]+\]/ {
  close_finding()
  match($0, /#[0-9]+/); num = substr($0, RSTART+1, RLENGTH-1) + 0
  match($0, /\[[A-Z]+\]/); sev = substr($0, RSTART+1, RLENGTH-2)
  n++
  if (num != n) errs[++ne] = "Numeração fora de sequência: esperado #" n ", encontrado #" num "."
  r = rank(sev)
  if (r == 0) errs[++ne] = "Severidade desconhecida em #" num ": [" sev "]."
  else if (r < last_rank) errs[++ne] = "Ordem de severidade quebrada em #" num " (" sev " depois de um nível menor)."
  if (r > last_rank) last_rank = r
  count[sev]++
  cur = num; has_file = 0
  next
}
/^File:/ { if ($0 ~ /:[0-9]+/) has_file = 1 }
/^CRITICAL: *[0-9]+ *\| *HIGH: *[0-9]+ *\| *MEDIUM: *[0-9]+ *\| *LOW: *[0-9]+/ {
  has_summary = 1
  line = $0; gsub(/[^0-9|]/, "", line); split(line, v, "|")
  sc = v[1]+0; sh = v[2]+0; sm = v[3]+0; sl = v[4]+0
}
/^Total: *[0-9]+ findings/ { has_total = 1; match($0, /[0-9]+/); total = substr($0, RSTART, RLENGTH) + 0 }
/Proceed with refactoring \(Phase 3\)\? \[y\/n\]/ { has_prompt = 1 }
END {
  close_finding()
  c = count["CRITICAL"]+0; h = count["HIGH"]+0; m = count["MEDIUM"]+0; l = count["LOW"]+0
  if (!has_summary) errs[++ne] = "Linha de Summary ausente (CRITICAL: n | HIGH: n | MEDIUM: n | LOW: n)."
  else if (sc != c || sh != h || sm != m || sl != l)
    errs[++ne] = sprintf("Summary diverge dos findings: Summary diz CRITICAL %d | HIGH %d | MEDIUM %d | LOW %d, mas os títulos somam CRITICAL %d | HIGH %d | MEDIUM %d | LOW %d.", sc, sh, sm, sl, c, h, m, l)
  if (!has_total) errs[++ne] = "Linha \"Total: N findings\" ausente."
  else if (total != n) errs[++ne] = sprintf("Total diz %d findings, mas há %d títulos de finding.", total, n)
  if (n < 5) errs[++ne] = sprintf("Apenas %d findings (mínimo 5): revise a varredura.", n)
  if (c + h < 1) errs[++ne] = "Nenhum finding CRITICAL ou HIGH: revise a varredura."
  if (!has_prompt) errs[++ne] = "Falta a pergunta final \"Proceed with refactoring (Phase 3)? [y/n]\"."
  printf "Findings: %d (CRITICAL %d | HIGH %d | MEDIUM %d | LOW %d)\n", n, c, h, m, l
  if (ne == 0) { print "OK: relatório consistente com o template."; exit 0 }
  for (i = 1; i <= ne; i++) print "ERRO: " errs[i]
  exit 1
}
' "$report"
