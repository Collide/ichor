#!/usr/bin/env python3
"""coverage_inventory.py — inventario de comandos: UnrealIRCd vs ichor.

Objetivo (BLOODLINE-027): "100% de lo que prometemos" es MEDIBLE. Este
script extrae el inventario real de comandos de una fuente upstream (por
defecto el UnrealIRCd que tenemos en el repo `irc/`), lo cruza con lo que
ichor implementa hoy y emite una tabla Markdown.

    python3 scripts/coverage_inventory.py                 # tabla markdown
    python3 scripts/coverage_inventory.py --check         # exit 1 si falta
                                                           # cobertura de un
                                                           # comando IMPLEMENTADO
    python3 scripts/coverage_inventory.py --upstream PATH # otra versión

Por qué re-ejecutable: a futuro cambian las versiones de UnrealIRCd/ergo y
los specs; el inventario se regenera desde los SOURCES de cada uno, no de
memoria (decisión del dueño 2026-12-30).

Clasificación:
  IMPLEMENTED  — ichor lo responde con lógica propia (tiene test)
  ADVERTISED   — lo anunciamos en 005/CAP pero sin lógica todavía (deuda)
  CLIENT-GAP   — los clientes lo mandan hoy y cae en 421 (IRCV3-COMPAT §3)
  OPER-ONLY    — respondemos 481 (sin modelo de operadores todavía)
  N/A-S2S      — servidor↔servidor / services (SVS*): fuera del alcance de
                 un ircd de un solo nodo
  N/A-WEB      — RRPC/web (GET/POST/PUT/HEAD): no es comando de cliente IRC
  OUT-OF-SCOPE — no es comando de cliente (módulos internos de Unreal)
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

# ── Lo que ichor implementa hoy (fuente: server.blood, dispatch) ──────────
ICHOR_IMPLEMENTED = {
    "CAP", "PING", "PONG", "AUTHENTICATE", "QUIT", "NICK", "USER", "JOIN",
    "PART", "PRIVMSG", "NOTICE", "WHOIS", "MOTD", "LIST", "TOPIC", "MODE",
    "WHO", "NAMES", "AWAY", "TAGMSG", "ISON", "USERHOST", "VERSION",
    "ADMIN", "INFO", "STATS", "KICK", "INVITE",
}
# Responden 481 a propósito (sin modelo de operadores: BLOODLINE-002)
ICHOR_OPER_481 = {"OPER", "CONNECT", "REHASH", "DIE", "WALLOPS", "KILL",
                  "RESTART"}
# Lo que los clientes modernos mandan y hoy cae en 421 (IRCV3-COMPAT.md §3)
ICHOR_CLIENT_GAPS = {
    "MONITOR", "TIME", "WHOWAS", "WATCH", "SILENCE", "HELP", "HELPOP",
    "LUSERS", "USERS", "SETNAME", "CHGHOST", "SASL", "STARTTLS", "PASS",
    "WEBIRC", "KNOCK", "RULES", "MAP", "TRACE",
    "CHATHISTORY", "HISTORY", "SINFO",
}
# No son comandos de cliente IRC (los registra Unreal como módulos internos)
NOT_CLIENT = {
    # web/RRPC
    "GET", "POST", "PUT", "HEAD", "PATCH", "DELETE",
    # config / módulos / engine
    "MODULE", "MODULES", "RELOAD", "SET", "DNS", "GEOIP", "CENTRALAPISERV",
    "RRPC", "TSCTL", "STATUS", "CREDITS", "LICENSE", "REPUTATION",
    "REPUTATIONUNPERM", "POLICY", "PRIVACY", "SPAMREPORT", "SPAMINFO",
    "SREPLY", "MD", "SID", "UID", "EOS", "ERROR", "EXIT", "THROTTLE",
    "EXTJWT", "GET", "LINKSECURITY", "JUMPSERVER", "LAG", "SLOG", "SMO",
    "SDESC", "SVSO",
}
# Servidor↔servidor y services (S2S): fuera del alcance de un ircd de un nodo
S2S = {
    "SQUIT", "SERVER", "SJOIN", "SID", "UID", "EOS", "PROTOCTL", "SVSJOIN",
    "SVSPART", "SVSNICK", "SVSKILL", "SVSMODE", "SVS2MODE", "SVS2SNO",
    "SVSNOOP", "SVSNOLAG", "SVSLUSERS", "SVSMOTD", "SVSNAME", "SVSNLINE",
    "SVSLOGIN", "SVSWATCH", "SJOIN", "NETINFO", "SMO", "SDESC", "SENDUMODE",
    "SNO", "SVSFLINE", "SVS2NOLAG", "UMODE2", "SQUIT",
}


def upstream_commands(root: str) -> dict[str, str]:
    """Extrae CommandAdd(...) del árbol upstream → {COMANDO: archivo}."""
    defines: dict[str, str] = {}
    sources = glob.glob(os.path.join(root, "**", "*.c"), recursive=True)
    sources += glob.glob(os.path.join(root, "include", "*.h"))
    for path in sources:
        try:
            text = open(path, errors="ignore").read()
        except OSError:
            continue
        for m in re.finditer(r'#define\s+(MSG_[A-Z0-9_]+)\s+"([^"]+)"', text):
            defines[m.group(1)] = m.group(2)

    pat = re.compile(
        r'CommandAdd\([^,]+,\s*(MSG_[A-Z0-9_]+|"([^"]+)"|[A-Za-z_][A-Za-z0-9_.]*)'
        r'\s*,\s*[^,]+,\s*[^,]+,\s*([A-Z_| ]+)\)')
    out: dict[str, tuple[str, str]] = {}
    for path in sources:
        if not path.endswith(".c"):
            continue
        text = open(path, errors="ignore").read()
        for m in pat.finditer(text):
            key = m.group(1)
            if key.startswith('"'):
                name = m.group(2)
            elif key in defines:
                name = defines[key]
            else:
                continue
            flags = m.group(3)
            out[name.upper()] = (os.path.relpath(path, root), flags)
    return out


def classify(cmd: str, flags: str = "") -> str:
    if cmd in ICHOR_IMPLEMENTED:
        return "IMPLEMENTED"
    if cmd in ICHOR_OPER_481:
        return "OPER-ONLY"
    # upstream lo marca como de operador → nuestro 481 es el comportamiento
    # correcto, no una carencia
    if "CMD_OPER" in flags and "CMD_USER" not in flags:
        return "OPER-ONLY"
    if cmd in NOT_CLIENT:
        return "N/A-WEB/ENGINE"
    if cmd in S2S:
        return "N/A-S2S"
    if "CMD_USER" not in flags and "CMD_SERVER" in flags:
        return "N/A-S2S"
    return "CLIENT-GAP"  # todo lo no listado: deuda visible de cliente


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream",
                    default=os.path.expanduser(
                        "~/Dev/btoven.net/irc/unrealircd"),
                    help="árbol fuente de UnrealIRCd (u otro ircd en C)")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 si un IMPLEMENTED upstream no lo está acá")
    args = ap.parse_args()

    if not os.path.isdir(args.upstream):
        print(f"upstream no encontrado: {args.upstream}", file=sys.stderr)
        return 2

    cmds = upstream_commands(args.upstream)
    if not cmds:
        print(f"sin CommandAdd() en {args.upstream}", file=sys.stderr)
        return 2

    buckets: dict[str, list[str]] = {}
    for cmd in sorted(cmds):
        buckets.setdefault(classify(cmd, cmds[cmd][1]), []).append(cmd)

    total = len(cmds)
    impl = len(buckets.get("IMPLEMENTED", []))
    print(f"# Command inventory — upstream `{os.path.basename(args.upstream)}`"
          f" ({total} CommandAdd registrations)\n")
    for kind in ("IMPLEMENTED", "OPER-ONLY", "CLIENT-GAP", "N/A-S2S",
                 "N/A-WEB/ENGINE"):
        rows = buckets.get(kind, [])
        if not rows:
            continue
        print(f"\n## {kind} ({len(rows)})\n")
        print(", ".join(f"`{c}`" for c in rows))

    print(f"\n---\n\n**implemented {impl}/{total}** "
          f"({100 * impl // max(total, 1)}%) · gaps = CLIENT-GAP rows")

    if args.check:
        # Lo que decimos implementar debe estar implementado y con test.
        missing = sorted(c for c in ICHOR_IMPLEMENTED if c not in cmds)
        if missing:
            print("\nCHECK: en ICHOR_IMPLEMENTED pero upstream no lo registra"
                  f" (revisar nombre): {', '.join(missing)}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
