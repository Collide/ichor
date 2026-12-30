#!/usr/bin/env bash
# deploy.sh — instalación/despliegue IDEMPOTENTE de ichor (local; el remoto
# reusa este script con la misma fuente de verdad en el repo).
#
# Contrato de idempotencia (por qué esto corre en producción y en GitHub):
#   - re-ejecutar SIEMPRE converge al mismo estado (nunca degrada)
#   - la config vive en deploy/ (repo) → cmp detecta drift vs la máquina
#   - restart SOLO si algo cambió (no caemos conexiones por correrlo dos veces)
#   - cero secretos en el repo; gate de disco ≥8 GB (lección testers-rust)
#   - health checks al final: si no responde, exit 1
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.blood/bin:$PATH"

changed=0

# 0. Gate de disco (los binarios de Blood + cache crecen)
free=$(df --output=avail -B1G . | tail -1 | tr -d ' ')
if [ "$free" -lt 8 ]; then
    echo "FAIL: disco libre ${free}G < 8G (gate BUILD-001)" >&2
    exit 1
fi
echo "disco: ${free}G libres ✓"

# 0b. build.blood — sello de build (BLOODLINE-024): fecha + commit + nº de
#     tests + compile time. Se regenera ANTES de los gates (si el archivo
#     quedó roto a mano, éste lo auto-sana) y de nuevo después con el nº de
#     tests real.
if git rev-parse --git-dir >/dev/null 2>&1; then
    bd="$(git log -1 --format=%cs)"
    gh="$(git rev-parse --short HEAD)"
else
    bd="$(date -u +%F)"
    gh="nosrc"
fi
grab_const() { # <nombre> → valor del const en build.blood (vacío si no está)
    grep -o "$1: str = \"[^\"]*\"" build.blood 2>/dev/null | sed 's/.*"\(.*\)"/\1/' || true
}
taken="$(grab_const BUILD_TAKEN)"; taken="${taken:---}"
tests_n="$(grab_const TESTS_TOTAL)"; tests_n="${tests_n:-0}"

# gen_build <BUILD_TAKEN> <TESTS_TOTAL> → escribe build.blood SOLO si difiere
gen_build() {
    local t="$1" n="$2" tmp
    tmp="$(mktemp)"
    printf 'namespace ircv32\n\n// Generado por scripts/deploy.sh (0b) — git HEAD + duración del build + nº\n// de tests de los gates. Commitear junto al push: mismo HEAD + mismos gates\n// → mismo contenido → sin drift. Fuente de verdad: git y `blood test`.\npub const BUILD_DATE: str = "%s"\npub const GIT_HASH: str = "%s"\npub const BUILD_TAKEN: str = "%s"\npub const TESTS_TOTAL: str = "%s"\n' \
        "$bd" "$gh" "$t" "$n" > "$tmp"
    if cmp -s "$tmp" build.blood 2>/dev/null; then
        rm -f "$tmp"; echo same
    else
        cp "$tmp" build.blood; rm -f "$tmp"; echo changed
    fi
}

if [ "$(gen_build "$taken" "$tests_n")" = changed ]; then
    changed=1
    echo "build.blood: regenerado ($bd $gh · $tests_n tests)"
else
    echo "build.blood: al día ($bd $gh · $tests_n tests)"
fi

# 0c. Gates (BLOODLINE-024) — la puerta del deploy: check + test + lint.
#     El nº de tests que salga acá es el que viaja al MOTD.
blood check >/dev/null
if ! tout="$(blood test 2>&1)"; then
    echo "FAIL: blood test" >&2; printf '%s\n' "$tout" >&2; exit 1
fi
if ! lintout="$(blood lint 2>&1)"; then
    echo "FAIL: blood lint" >&2; printf '%s\n' "$lintout" >&2; exit 1
fi
tests_fresh="$(printf '%s' "$tout" | grep -o 'passed=[0-9]*' | tail -1 | cut -d= -f2 || true)"
tests_fresh="${tests_fresh:-0}"
if [ "$tests_fresh" != "$tests_n" ]; then
    tests_n="$tests_fresh"
    if [ "$(gen_build "$taken" "$tests_n")" = changed ]; then
        changed=1
        echo "build.blood: nº de tests actualizado → $tests_n"
    fi
fi
echo "gates: check ✓ · test $tests_n ✓ · lint ✓"

# 1. Build — solo si hay fuentes más nuevas que el binario. Mide la
#    compilación y la sella en build.blood (bucket estable, sin drift); si el
#    sello cambió se recompila una vez para que el binario lo lleve dentro.
mkdir -p dist
if [ ! -x dist/ichor-ircd ] || [ -n "$(find . -name '*.blood' -newer dist/ichor-ircd -print -quit)" ]; then
    t0=$(date +%s%N)
    blood build -o dist/ichor-ircd.tmp
    t1=$(date +%s%N)
    secs=$(awk -v a="$t0" -v b="$t1" 'BEGIN{printf "%.2f",(b-a)/1e9}')
    bucket=$(awk -v s="$secs" 'BEGIN{
        if (s<1) print "<1s"; else if (s<10) print "~5s"; else if (s<30) print "~20s"; else print "~1m+"}')
    if [ "$(gen_build "$bucket" "$tests_n")" = changed ]; then
        blood build -o dist/ichor-ircd.tmp
    fi
    mv -f dist/ichor-ircd.tmp dist/ichor-ircd
    changed=1
    echo "build: binario regenerado (${secs}s → sello $bucket)"
else
    echo "build: binario fresco, skip"
fi

# 2. Unidades systemd — instalar SOLO si difieren del repo (drift detection)
install_unit() {
    local name="$1"
    local src="$2"
    local dst="$HOME/.config/systemd/user/$name"
    if ! cmp -s "$src" "$dst" 2>/dev/null; then
        mkdir -p "$(dirname "$dst")"
        cp "$src" "$dst"
        changed=1
        echo "unit: $name actualizada"
    else
        echo "unit: $name sin cambios"
    fi
}
install_unit bloodline-ircd.service deploy/systemd/bloodline-ircd.service
install_unit thelounge-bloodline.service deploy/systemd/thelounge-bloodline.service

# 3. Config de theLounge — misma regla (repo = fuente de verdad)
if ! cmp -s deploy/thelounge/config.js "$HOME/.thelounge-bloodline/config.js" 2>/dev/null; then
    mkdir -p "$HOME/.thelounge-bloodline"
    cp deploy/thelounge/config.js "$HOME/.thelounge-bloodline/config.js"
    changed=1
    echo "lounge: config actualizada"
else
    echo "lounge: config sin cambios"
fi

# 4. Aplicar — daemon-reload siempre (barato); restart solo si changed
systemctl --user daemon-reload
systemctl --user enable bloodline-ircd.service thelounge-bloodline.service >/dev/null 2>&1
if [ "$changed" -eq 1 ]; then
    systemctl --user restart bloodline-ircd.service thelounge-bloodline.service
    echo "servicios: restart aplicado (hubo cambios)"
else
    systemctl --user start bloodline-ircd.service thelounge-bloodline.service 2>/dev/null || true
    echo "servicios: sin cambios (solo ensure-up)"
fi
sleep 3

# 5. Health checks — siempre, aunque no haya cambiado nada
fail=0
if ! systemctl --user is-active --quiet bloodline-ircd; then
    echo "FAIL: bloodline-ircd inactivo" >&2; fail=1
fi
if ! python3 - <<'PY'
import socket, sys
try:
    s = socket.create_connection(("127.0.0.1", 34122), timeout=3)
    s.sendall(b"PING :deploy\r\n"); s.settimeout(3)
    ok = b"PONG" in s.recv(1024)
    sys.exit(0 if ok else 1)
except Exception:
    sys.exit(1)
PY
then
    echo "FAIL: ircd no responde PONG en :34122" >&2; fail=1
fi
if ! curl -sf -o /dev/null --max-time 5 http://127.0.0.1:34242/; then
    echo "FAIL: theLounge no responde HTTP en :34242" >&2; fail=1
fi
[ "$fail" -eq 0 ] || exit 1

echo "DEPLOY OK (idempotente, changed=$changed) · ircd :34122 ✓ · lounge :34242 ✓"
