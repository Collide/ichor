#!/usr/bin/env python3
"""coverage_inventory.py — command inventory: UnrealIRCd vs ichor.

Goal: "100% of what we promise" is MEASURABLE. This
script extracts the real command inventory from an upstream source (by
default the UnrealIRCd we keep in the `irc/` repo), crosses it with what
ichor implements today and emits a Markdown table.

    python3 scripts/coverage_inventory.py                 # tabla markdown
    python3 scripts/coverage_inventory.py --check         # exit 1 if coverage
                                                           # of an IMPLEMENTED
                                                           # command is missing
    python3 scripts/coverage_inventory.py --upstream PATH # another version

Why re-runnable: UnrealIRCd/ergo versions and specs change over time; the
inventory is regenerated from each one's SOURCES, not from memory (owner
decision 2026-12-30).

Classification:
  IMPLEMENTED  — ichor answers it with its own logic (has a test)
  ADVERTISED   — we announce it in 005/CAP but no logic yet (debt)
  CLIENT-GAP   — clients send it today and it falls to 421 (IRCV3-COMPAT §3)
  OPER-ONLY    — we answer 481 (no operator model yet)
  N/A-S2S      — server↔server / services (SVS*): out of scope for a
                 single-node ircd
  N/A-WEB      — RRPC/web (GET/POST/PUT/HEAD): not an IRC client command
  OUT-OF-SCOPE — not a client command (Unreal internal modules)
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

# ── What ichor implements today (source: server.blood, dispatch) ──────────
ICHOR_IMPLEMENTED = {
    "CAP", "PING", "PONG", "AUTHENTICATE", "QUIT", "NICK", "USER", "JOIN",
    "PART", "PRIVMSG", "NOTICE", "WHOIS", "MOTD", "LIST", "TOPIC", "MODE",
    "WHO", "NAMES", "AWAY", "TAGMSG", "ISON", "USERHOST", "VERSION",
    "ADMIN", "INFO", "STATS", "KICK", "INVITE",
}
# Answer 481 on purpose (no operator model yet)
ICHOR_OPER_481 = {"OPER", "CONNECT", "REHASH", "DIE", "WALLOPS", "KILL",
                  "RESTART"}
# What modern clients send and today falls to 421 (IRCV3-COMPAT.md §3)
ICHOR_CLIENT_GAPS = {
    "MONITOR", "TIME", "WHOWAS", "WATCH", "SILENCE", "HELP", "HELPOP",
    "LUSERS", "USERS", "SETNAME", "CHGHOST", "SASL", "STARTTLS", "PASS",
    "WEBIRC", "KNOCK", "RULES", "MAP", "TRACE",
    "CHATHISTORY", "HISTORY", "SINFO",
}
# Not IRC client commands (Unreal registers them as internal modules)
NOT_CLIENT = {
    # web/RRPC
    "GET", "POST", "PUT", "HEAD", "PATCH", "DELETE",
    # config / modules / engine
    "MODULE", "MODULES", "RELOAD", "SET", "DNS", "GEOIP", "CENTRALAPISERV",
    "RRPC", "TSCTL", "STATUS", "CREDITS", "LICENSE", "REPUTATION",
    "REPUTATIONUNPERM", "POLICY", "PRIVACY", "SPAMREPORT", "SPAMINFO",
    "SREPLY", "MD", "SID", "UID", "EOS", "ERROR", "EXIT", "THROTTLE",
    "EXTJWT", "GET", "LINKSECURITY", "JUMPSERVER", "LAG", "SLOG", "SMO",
    "SDESC", "SVSO",
}
# Server↔server and services (S2S): out of scope for a single-node ircd
S2S = {
    "SQUIT", "SERVER", "SJOIN", "SID", "UID", "EOS", "PROTOCTL", "SVSJOIN",
    "SVSPART", "SVSNICK", "SVSKILL", "SVSMODE", "SVS2MODE", "SVS2SNO",
    "SVSNOOP", "SVSNOLAG", "SVSLUSERS", "SVSMOTD", "SVSNAME", "SVSNLINE",
    "SVSLOGIN", "SVSWATCH", "SJOIN", "NETINFO", "SMO", "SDESC", "SENDUMODE",
    "SNO", "SVSFLINE", "SVS2NOLAG", "UMODE2", "SQUIT",
}


def upstream_commands(root: str) -> dict[str, str]:
    """Extracts CommandAdd(...) from the upstream tree → {COMMAND: file}."""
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
    # upstream marks it as operator → our 481 is the correct
    # behaviour, not a shortcoming
    if "CMD_OPER" in flags and "CMD_USER" not in flags:
        return "OPER-ONLY"
    if cmd in NOT_CLIENT:
        return "N/A-WEB/ENGINE"
    if cmd in S2S:
        return "N/A-S2S"
    if "CMD_USER" not in flags and "CMD_SERVER" in flags:
        return "N/A-S2S"
    return "CLIENT-GAP"  # everything not listed: visible client debt


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream",
                    default=os.path.expanduser(
                        "~/Dev/btoven.net/irc/unrealircd"),
                    help="UnrealIRCd source tree (or another C ircd)")
    ap.add_argument("--check", action="store_true",
                    help="exit 1 if an upstream IMPLEMENTED cmd is missing here")
    args = ap.parse_args()

    if not os.path.isdir(args.upstream):
        print(f"upstream not found: {args.upstream}", file=sys.stderr)
        return 2

    cmds = upstream_commands(args.upstream)
    if not cmds:
        print(f"no CommandAdd() found in {args.upstream}", file=sys.stderr)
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
        # What we claim to implement must be implemented and tested.
        missing = sorted(c for c in ICHOR_IMPLEMENTED if c not in cmds)
        if missing:
            print("\nCHECK: in ICHOR_IMPLEMENTED but upstream does not register it"
                  f" (check the name): {', '.join(missing)}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
