# PROTOCOL-COVERAGE.md — what we promise, and the proof

> **Rule:** we only claim what we test.
> "IRCv3.2 core + strict RFC1459/2812 parser, see `conformance-irc.json`" —
> never "IRC certified" or "works with every network".
>
> This file is the **operational definition** of that promise: every command
> we say we implement, mapped to the test that proves it, plus the honest
> list of what we do *not* implement yet.

## 1. Method (regenerate when upstream changes)

The command inventory is **extracted from source**, not remembered — when we
bump UnrealIRCd (or add another ircd as a reference) we re-run the same
extraction against *its* tree:

```bash
python3 scripts/coverage_inventory.py                    # markdown table
python3 scripts/coverage_inventory.py --upstream /path/to/other-ircd
python3 scripts/coverage_inventory.py --check            # CI gate
make coverage                                            # same, via Makefile
```

It parses `CommandAdd(handle, MSG_X, fn, params, flags)` from the local
UnrealIRCd tree (`~/Dev/btoven.net/irc/unrealircd`, 6.x) and classifies each
registration by the **flags upstream itself declares** (`CMD_OPER`,
`CMD_SERVER`, …), so "oper-only" and "server-to-server" are not our opinion.

### Current inventory (2026-12-30, UnrealIRCd 6.x local tree — 162 registrations)

| Bucket | Count | Meaning for ichor |
|---|---|---|
| **IMPLEMENTED** | 28 | answered with real logic **and covered by a test** |
| **OPER-ONLY** | 18 | upstream flags them `CMD_OPER` → our `481` matches upstream behaviour |
| **CLIENT-GAP** | 51 | client-facing commands that still fall through to `421` (the debt) |
| **N/A-S2S** | 31 | server↔server / services (`SVS*`) — out of scope for a single-node client-facing server |
| **N/A-WEB/ENGINE** | 34 | RRPC/web (`GET/POST/PUT/HEAD`) and internal engine commands |

**IMPLEMENTED (28):**
`ADMIN`, `AUTHENTICATE`, `AWAY`, `CAP`, `INFO`, `INVITE`, `ISON`, `JOIN`,
`KICK`, `LIST`, `MODE`, `MOTD`, `NAMES`, `NICK`, `NOTICE`, `PART`, `PING`,
`PONG`, `PRIVMSG`, `QUIT`, `STATS`, `TAGMSG`, `TOPIC`, `USER`, `USERHOST`,
`VERSION`, `WHO`, `WHOIS`

**OPER-ONLY (18, answered `481`):**
`CONNECT`, `DIE`, `ELINE`, `GLINE`, `GZLINE`, `KILL`, `KLINE`, `OPER`,
`REHASH`, `RESTART`, `SHUN`, `SPAMFILTER`, `SPAMINFO`, `TEMPSHUN`, `TKL`,
`TLINE`, `WALLOPS`, `ZLINE`

**N/A-S2S (31):** the `SVS*`/`SJOIN`/`SQUIT`/`PROTOCTL` family — needed only
when we do S2S linking, at which point they move into scope.

**CLIENT-GAP (51) — the actual debt**, prioritised in
[`IRCV3-COMPAT.md`](IRCV3-COMPAT.md) §3 (P0→P3). Head of the queue:
`MONITOR`, `WHOWAS`, `TIME`, `HELP`/`HELPOP`, `LUSERS`, `ISUPPORT`, `CYCLE`,
`KNOCK`, `SILENCE`, `WATCH`, `LINKS`, `MAP`, `TRACE`, `RULES`, `SETNAME`,
`CHGHOST`, `SASL`/`STARTTLS`, `PASS`, `WEBIRC`, `BATCH`, `CHATHISTORY`.

> Note: `SAJOIN`/`SAMODE`/`SAPART`/`GLOBOPS`/`LOCOPS`/`STAFF`/`IRCOPS` are
> upstream *oper* commands that its flags don't mark `CMD_OPER`; for us they
> behave as oper-only (`481`) until an oper model exists.

## 2. Test mapping — every implemented command has a test

| Command | Covered by (test) | File |
|---|---|---|
| `CAP` | `full registration with CAP produces 001` · `005 with CHANMODES/…` | `server.blood` |
| `NICK` | `invalid nicks → 432, no params → 431` · `433 with target *` · `M2b: nick in use between clients → 433` · `NICK change is announced in the channel and frees the old nick` | `server.blood`, `irc_ops_tests.blood` |
| `USER` | `without CAP, NICK+USER register directly` | `server.blood` |
| `PING`/`PONG` | `PING answers PONG before registration` | `server.blood` |
| `JOIN` | `M2b: JOIN lists every member in 353` · `first joiner gets +o` · `+i requires invite (473)` | `server.blood`, `irc_ops_tests.blood` |
| `PART` | `M2b: PART stops receiving and is announced` · `QUIT clears ops/voices…` | `server.blood`, `irc_ops_tests.blood` |
| `PRIVMSG`/`NOTICE` | `M2b: PRIVMSG broadcast to the whole channel` · `directed PM goes only to the recipient` · `+n blocks outsiders (404)` · `+m mutes those without voice (404)` | `server.blood`, `irc_ops_tests.blood` |
| `MODE` | `M2b: MODE channel →324/329; MODE nick →221` · `op grants voice…` · `without op you cannot change mode (482)` · `unsupported mode → 472` · `MODE query returns the real modes` | `server.blood`, `irc_ops_tests.blood` |
| `TOPIC` | `only an op can set TOPIC…` · `TOPIC of nonexistent channel → 403; of non-member → 442` | `irc_ops_tests.blood` |
| `KICK` | `real KICK removes the user…` · `KICK by non-op → 482 and from outside the channel → 442` · `op promotes another op and can kick them with KICK` | `irc_ops_tests.blood` |
| `INVITE` | `+i requires invite (473) and INVITE opens it` · `INVITE to an existing nick → 401` | `irc_ops_tests.blood`, `server.blood` |
| `WHO` | `M2b: WHO channel →352 per member + final 315` · `channel WHO marks @ and + in the flags` | `server.blood`, `irc_ops_tests.blood` |
| `NAMES` | `M2b: explicit NAMES lists everyone (theLounge asks for it after JOIN)` · prefix `@/+` (see above) | `server.blood`, `irc_ops_tests.blood` |
| `WHOIS` | `M2b: cross-user WHOIS with canonical format (host + *)` · `ircd: real WHOIS against the registry` · `319` with channels/prefixes | `server.blood` |
| `AWAY` | `AWAY (sent by theLounge on registration) — 305/306 + flag G in WHO` | `server.blood` |
| `MOTD` | `single MOTD — burst and /MOTD say the same` | `server.blood` |
| `LIST` | covered in `informative commands…` (321/322/323) | `server.blood` |
| `ISON`/`USERHOST` | `informative commands answer instead of 421` (303/302) | `server.blood` |
| `VERSION`/`ADMIN`/`INFO`/`STATS` | `informative commands answer instead of 421` (351/256/371/219/461) | `server.blood` |
| `TAGMSG` | `TAGMSG never answers 421 (message-tags cap ACKed)` | `server.blood` |
| `QUIT` | `M2b: QUIT clears state and announces to shared-channel users` · `QUIT clears ops/voices…` | `server.blood`, `irc_ops_tests.blood` |
| oper-only group | `KICK by non-op → 482` + `481` for `OPER/CONNECT/REHASH/DIE/WALLOPS/KILL/RESTART` | `server.blood` |
| parser/serializer | 13 protocol tests + 3 property/fuzz tests (128+ seeds) + UnrealIRCd CVE corpus (238 inputs, 0 traps) | `protocol_tests.blood` |

**Totals:** `blood test` = **107 tests, 0 failures** · `blood lint` = 0 ·
`blood check` = ok · `make smoke-ircd` = E2E with a real client handshake.

**Where the tests came from (honest accounting):** 57 written by hand across
`server.blood` / `irc_ops_tests.blood` / `protocol_tests.blood`, **50 written
by the free model** through an automated benchmark run and merged after review —
`irc_nickquit_tests.blood` (7), `irc_modetopic_tests.blood` (12),
`irc_numerics_tests.blood` (10), `irc_errors_tests.blood` (14),
`irc_regcap_tests.blood` (7). Shared helpers live in
`testkit_tests.blood` (`t_all/t_to/t_has/t_find/t_reg/t_join`) so generated
files never redefine them.

## 3. Modes — what `MODE` really does today

| Mode | State | Enforced on |
|---|---|---|
| `+o` / `-o` | ✅ real (first joiner gets it, broadcast `MODE #c +o nick`) | `MODE` (482 for non-ops), `KICK` (482), `TOPIC` (482), `WHO`/`NAMES`/`WHOIS` prefixes `@` |
| `+v` / `-v` | ✅ real | `MODE` (482), `+m` speaking, prefixes `+` |
| `n` (default on) | ✅ | `PRIVMSG` from outside → `404` |
| `t` (default on) | ✅ | `TOPIC` set by non-op → `482` |
| `m` | ✅ | `PRIVMSG` without voice/op → `404` |
| `i` | ✅ | `JOIN` without invite → `473` (invite granted by `INVITE`, consumed on join) |
| `b`/`e`/`I` lists | ⚠️ queried (empty `348/349`), not settable | — |
| `k`, `l`, and everything else | ❌ → `472` (honest) and **not advertised** in `005` | — |

`005` advertises exactly what is enforced:
`CHANMODES=,,,imnt PREFIX=(ov)@+ STATUSMSG=@+ MODES=4 NICKLEN=30`.

## 4. Definition of done for "100% coverage"

1. **Of what we promise:** every `IMPLEMENTED` command above has ≥1 test
   (table in §2) — **met today (28/28, 57 tests green)**.
2. **Of what clients need:** the `CLIENT-GAP` list (§1) shrinks to the set
   marked "not applicable for our clients" in `IRCV3-COMPAT.md` §3 — **open**.
3. **Of what upstream supports:** re-run `make coverage` after every upstream
   bump; the delta *is* the work list.

## 5. Where tests are generated (free models, automated runs)

`benchmarks/tasks-protocol-coverage.yaml` + `benchmarks/matrix-free.yaml` —
matrix runs where free/unlimited models write new tests in a temporary
worktree; the gate is objective (`blood test` must end `failed=0`), so a run
either yields **code we can merge** or it doesn't count. The runner deletes
its worktree, so each prompt copies the finished file to
a staging directory **outside** the worktree, for review + merge.

**First campaign — 5/5 tasks OK, $0, 895 s total:**

| Task | Time | Tests |
|---|---|---|
| `proto-nick-quit-part` | 215.7 s | 7 |
| `proto-modes-topic` | 140.7 s | 12 |
| `proto-numerics-whois-who` | 178.1 s | 10 |
| `proto-errors-and-gates` | 195.5 s | 14 |
| `proto-registration-cap-motd` | 165.1 s | 7 |
| **total** | **895 s ≈ 15 min** | **50 merged, suite 64 → 107** |

Ledger: one JSON row per run. Re-run the campaign any time — the runner
skips cells it has already recorded, so it only ever adds new work.

Honesty note: the model's output was **reviewed
and gated**, not trusted — one generated file needed a lint fix (unused
local) before it could pass `make gates`.
