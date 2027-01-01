# Changelog

Notable changes to **Ichor** — the first IRCv3.2 implementation in Blood.
Dates are UTC; the project is `0.x`, so the protocol surface may still move.
Only user-visible changes are listed here.

## [0.1.1] — 2027-01-01

Naming, polish and repository hygiene after the first public day.
**This is a beta pre-release**: not security-audited, plain TCP, provided
as-is under [LICENSE](LICENSE).

### Changed

- **The project is Ichor everywhere**: service and unit names, benchmark
  fixtures and docs now use `ichor` (systemd units `ichor-ircd` and
  `thelounge-ichor`); the old provisional name is retired from all
  forward-facing surfaces.
- **README**: self-hosted origin first, the GitHub mirror as a labelled
  alternative, plus a pointer to the new [Roadmap](ROADMAP.md).
- Status block labels every `0.x` build as **beta / pre-release** with an
  explicit warning (not audited, plain TCP, do not expose directly).

### Fixed

- Defects that only showed up in a public checkout (path assumptions in
  scripts).
- `install.sh` no longer advertises deployment targets it does not ship.

### Added

- [Roadmap](ROADMAP.md) — the version plan and the path from S2S
  integration to an independent mesh.
- The development backlog is no longer part of the public tree.

## [0.1.0] — 2026-12-30

First public day: from scaffold to a functional multi-client IRC network.

### Added

- **IRCv3.2 protocol core** (`protocol.blood`) — strict RFC 1459/2812
  parser with message-tags (escapes `\s \: \r \n \\`), canonical
  serialization with byte-exact roundtrip, and clean rejection of hostile
  input (never a trap).
- **CAP negotiation** (`caps.blood`) — `LS 302`, whole-set `REQ` → ACK/NAK,
  `END`; advertises only what is really implemented.
- **Native IRC server** (`ircd.blood` + `server.blood`) — non-blocking
  accept loop, per-connection framing, registration (`001–005` + MOTD),
  `PING/PONG`, and real broadcast of `JOIN`/`PART`/`QUIT`/`NICK`/`PRIVMSG`
  between simultaneous clients.
- **Channel state** — first joiner becomes operator, `+o`/`+v` changes,
  enforced `+n`/`+m`/`+i`/`+t`, topic with lock, `KICK` with permissions,
  `@`/`+` prefixes in `353`, `NAMES`, `WHO` and `WHOIS`.
- **Command surface** — `WHOIS`, `WHO`, `NAMES`, `LIST`, `TOPIC`, `AWAY`,
  `INVITE`, `KICK`, `ISON`, `USERHOST`, `VERSION`, `ADMIN`, `INFO`, `STATS`,
  plus the standard error numerics (`401/403/404/421/431/432/433/441/442/
  451/461/472/473/481/482`). Oper-only commands answer `481` honestly.
- **Dynamic MOTD** — build stamp (date · commit · compile time · test
  count), benchmark numbers, adversarial-corpus result, documentation links
  and the sovereignty line; the burst and `/MOTD` are served from a single
  source so they can never drift apart.
- **Test suite: 107 tests** — unit, state-machine and property/fuzz tests,
  plus a usage sweep against a real client handshake.
- **Benchmark ledger** — one JSON row per run (`benchmarks/ledger.jsonl`):
  gates, fuzz seeds, corpus results and ns/op microbenchmarks.
- **Documentation** — `PROTOCOL-COVERAGE.md` (every promise mapped to its
  test) and `IRCV3-COMPAT.md` (what TheLounge, Halloy and Obby need, with a
  prioritised gap list).

### Security & correctness

- Hostile-input handling validated against **238 adversarial inputs** from
  the reference implementation's own fuzzing corpus: **0 traps**.
- Property testing found a real framing bug (a raw CR inside a parameter
  broke idempotency); the parser now rejects raw CR/LF in content, as
  RFC 2812 and the message-tags spec require.

### Changed

- Deployment is **idempotent**: re-running it reports `changed=0`, restarts
  nothing, and re-verifies health (ircd + web client) every time.

### Known limitations (pre-release)

No native TLS (terminate externally), no SASL, no `MONITOR`/`WHOWAS`/`TIME`,
no `k`/`l` channel modes, ban lists are queryable but not settable.
See `IRCV3-COMPAT.md` §3 for the prioritised list.
