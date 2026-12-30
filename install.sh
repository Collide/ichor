#!/usr/bin/env bash
# install.sh — one-line installer for Ichor.
#
#   curl -fsSL https://raw.githubusercontent.com/Collide/ichor/master/install.sh | sh
#
# What it does (nothing else, no sudo by default):
#   1. picks the binary: ./dist/ichor-ircd in a source checkout, otherwise the
#      asset attached to the latest GitHub Release (with SHA-256 verification
#      when the release publishes its checksums)
#   2. installs it to ${PREFIX:-$HOME/.local/bin}/ichor-ircd
#   3. prints the next three commands
#
# Idempotent: running it twice replaces the same file with the same bytes.
set -euo pipefail

REPO="Collide/ichor"
BIN="ichor-ircd"
PREFIX="${PREFIX:-$HOME/.local/bin}"
MIN_BYTES=100000          # anything smaller than this is not our binary

say() { printf '%s\n' "$*"; }
die() { printf 'install.sh: %s\n' "$*" >&2; exit 1; }

have() { command -v "$1" >/dev/null 2>&1; }

# ── 1. locate the binary ─────────────────────────────────────────────────
src=""
here="$(cd "$(dirname "$0" 2>/dev/null || echo .)" 2>/dev/null && pwd || echo .)"
if [ -x "$here/dist/$BIN" ]; then
    src="$here/dist/$BIN"
    say "install: using the local build ($src)"
else
    say "install: no local build found, looking at GitHub Releases…"
    have curl || die "curl is required to download a release"
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT

    # latest release -> asset -> checksum file -> verify -> keep
    api="https://api.github.com/repos/$REPO/releases/latest"
    if ! curl -fsSL --max-time 30 "$api" -o "$tmp/release.json"; then
        die "no release published yet for $REPO — build from source instead:
    git clone https://github.com/$REPO.git && cd ${REPO#*/}
    make gates && make lab-up"
    fi
    url="$(grep -o '"browser_download_url":[^,]*' "$tmp/release.json" \
          | grep -o 'https[^"]*' | grep "/$BIN" | head -1 || true)"
    [ -n "$url" ] || die "the latest release has no $BIN asset"
    curl -fsSL --max-time 120 "$url" -o "$tmp/$BIN"

    # checksums when the release ships them (best effort, never fatal)
    sum_url="$(grep -o '"browser_download_url":[^,]*' "$tmp/release.json" \
             | grep -o 'https[^"]*' | grep -E 'SHA256SUMS|checksums' | head -1 || true)"
    if [ -n "$sum_url" ] && have sha256sum; then
        curl -fsSL --max-time 30 "$sum_url" -o "$tmp/SHA256SUMS" || true
        if [ -f "$tmp/SHA256SUMS" ]; then
            (cd "$tmp" && grep " $BIN\$" SHA256SUMS | sha256sum -c - >/dev/null) \
                || die "SHA-256 mismatch — refusing to install"
            say "install: SHA-256 verified"
        fi
    fi
    src="$tmp/$BIN"
fi

# ── 2. sanity + install ──────────────────────────────────────────────────
[ -s "$src" ] || die "binary is empty"
size="$(wc -c < "$src" | tr -d ' ')"
[ "$size" -ge "$MIN_BYTES" ] || die "binary looks too small ($size bytes) — refusing"
chmod +x "$src"
mkdir -p "$PREFIX"
cp -f "$src" "$PREFIX/$BIN"

# ── 3. next steps ────────────────────────────────────────────────────────
say ""
say "installed: $PREFIX/$BIN ($size bytes)"
say ""
say "next:"
say "  $BIN --help            # if the build exposes it"
say "  make lab-up            # from a checkout: ircd + web client in seconds"
say "  # real deployment: bind 6667 (plaintext) or 6697 (TLS terminated in front)"
say "  # run it as a service: copy deploy/systemd/bloodline-ircd.service and adjust ExecStart"
say ""
say "docs: https://github.com/$REPO/blob/master/README.md"
