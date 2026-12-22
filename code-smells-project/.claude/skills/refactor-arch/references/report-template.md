# Template do Relatório de Auditoria (Fase 2)

O relatório é impresso no chat **e** salvo em Markdown. Use exatamente esta estrutura. O bloco principal fica dentro de uma cerca de código para preservar o alinhamento, como no exemplo.

## Regras de preenchimento

- **Ordem**: todos os CRITICAL, depois HIGH, MEDIUM, LOW. Dentro da mesma severidade, do maior para o menor impacto.
- **Numeração**: `#1`, `#2`... contínua no relatório todo.
- **File**: caminho relativo à raiz do projeto + linha(s) exata(s). Vários locais separados por vírgula: `models.py:28, models.py:47-50, models.py:92`.
- **Description**: concreta, cite o identificador/trecho (ex.: "`SECRET_KEY` = `'minha-chave-...'`"). Nunca genérica.
- **Impact**: consequência real (segurança, manutenção, performance, correção).
- **Recommendation**: ação + transformação do playbook (`P-xx`). Em CRITICAL e HIGH ela é um **compromisso**: a Fase 3 precisa aplicar cada ação por inteiro. Por isso:
  - leia as seções 3 a 3.4 de `mvc-guidelines.md` e o `P-xx` citado antes de escrever, e recomende exatamente o que eles mandam fazer (ex.: soft delete, e não "bloquear a exclusão", quando o histórico precisa sobreviver);
  - escreva ações concretas e verificáveis, separadas por `;`, sem alternativas em aberto ("ou", "se necessário", "avaliar");
  - dois findings sobre o mesmo trecho não podem recomendar coisas diferentes.
- **Summary**: as contagens devem bater com os findings listados; `Total` = soma.
- **Deprecated APIs**: se o AP-16 não tiver ocorrências, diga explicitamente "Nenhuma API deprecated encontrada para <stack/versão>".
- **Autoverificação** (obrigatória): depois de salvar, rode `bash .claude/skills/refactor-arch/scripts/check_report.sh <relatório>` e corrija até sair `OK`. Ele confere Summary × títulos, Total, numeração, ordem e `File:` com linha — nunca escreva as contagens de memória.
- **Sem invenção**: só registre o que viu no código. Evidência incompleta → título com `(possível)`, ex.: `### #9 [MEDIUM] Race condition no estoque (possível) (AP-10)`, e a dúvida explicada na descrição.
- Mínimo esperado: **5 findings** e **pelo menos 1 CRITICAL ou HIGH**. Se encontrar menos, revise a varredura antes de concluir que não existem.

## Estrutura

````markdown
# Architecture Audit Report — <nome-do-projeto>

```
================================
ARCHITECTURE AUDIT REPORT
================================
Project: <nome-do-diretório>
Stack:   <Linguagem> + <Framework> <versão>
Files:   <N> analyzed | ~<L> lines of code
Date:    <AAAA-MM-DD>

## Summary
CRITICAL: <n> | HIGH: <n> | MEDIUM: <n> | LOW: <n>

## Findings

### #1 [CRITICAL] <Título do anti-pattern> (AP-xx)
File: <arquivo>:<linha(s)>
Description: <o que foi encontrado, citando o código>
Impact: <consequência>
Recommendation: <ação> (P-xx)

### #2 [CRITICAL] ...

...

### #n [LOW] ...

================================
Total: <N> findings
================================
```

## Deprecated APIs
| Arquivo:linha | API deprecated | Substituto moderno |
|---|---|---|
| <arquivo:linha> | <api> | <substituto> |

## Proposed MVC structure (preview da Fase 3)
```
<árvore alvo resumida>
```

Phase 2 complete. Report saved to <caminho>.
Proceed with refactoring (Phase 3)? [y/n]
````

## Exemplo de finding bem escrito

```
### #2 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, models.py:47-50, models.py:110
Description: Queries montadas por concatenação de strings com dados do request, ex.: "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'".
Impact: Login bypass com `' OR '1'='1`, leitura e destruição de qualquer tabela.
Recommendation: Usar queries parametrizadas com placeholders `?` em todo acesso a dados (P-02).
```

## Exemplo de finding ruim (não faça)

```
### [HIGH] Código ruim
File: models.py
Description: O código tem problemas.
```
(sem linha, sem evidência, sem impacto, sem recomendação)
