#!/usr/bin/env bash
# bench.sh — runner de benchmark de bloodline (metodología audit06-benchmark):
# criterio objetivo, ledger JSONL, "un benchmark nunca rompe" (latencia alta
# es dato; la única falla es no obtener respuesta).
# Uso: bash scripts/bench.sh [SEEDS]   (default 512)
set -uo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.blood/bin:$PATH"

SEEDS="${1:-512}"
LEDGER="benchmarks/ledger.jsonl"
CORPUS="../irc/laboratory/harness/seeds"
mkdir -p benchmarks

ts="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

check_out="$(blood check 2>&1 | tail -1)"
check="ok"; echo "$check_out" | grep -q "^ok" || check="FAIL"

lint_out="$(blood lint 2>&1)"
lint_findings="$(echo "$lint_out" | grep -oE '[0-9]+ lint findings' | grep -oE '[0-9]+' | head -1 || echo '?')"
if [ -z "$lint_findings" ]; then lint_findings="?"; fi

test_out="$(blood test --seeds "$SEEDS" 2>&1 | tail -1)"
test_summary="$(echo "$test_out" | grep -oE '(ok|failed) listed=.*' | head -1 || echo "$test_out")"

corpus_out="n/a"
if [ -d "$CORPUS" ]; then
    corpus_out="$(blood run -- "$CORPUS" 2>&1 | tail -1 | tr -d '\n' || echo error)"
fi

micro="$(blood bench 2>&1 | awk '/ircv32\.bench/{printf "%s=%s ", $1, $2}' | tr -d '\n')"

line="$(printf '{"ts":"%s","seeds":%s,"check":"%s","lint_findings":"%s","test":"%s","corpus":"%s","micro":"%s"}' \
    "$ts" "$SEEDS" "$check" "$lint_findings" "$test_summary" "$corpus_out" "$micro")"
echo "$line" >> "$LEDGER"
echo "$line"
