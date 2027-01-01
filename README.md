# Ichor — IRC, reborn in Blood.

> **Status: 0.1.1 beta (pre-release — functional network).**
> **Warning:** not security-audited, speaks plain TCP — do not expose it
> directly to the internet (terminate TLS in front of it). Provided
> as-is under [LICENSE](LICENSE) (MIT + NOTICE). See the
> [Roadmap](ROADMAP.md) for what comes next.
> **What is ready:** a functional multi-client network with real channel
> state, **107 green tests**, an adversarial corpus gate (238 inputs → 0
> traps) and published benchmark numbers — see [Numbers](#numbers-measured-2026-12-30)
> and [Capacity](#capacity--projection-from-the-measurements-%EF%B8%8F).
> **What is not:** security audit and native TLS (the server speaks plain
> TCP today; terminate TLS in front of it with nginx/stream), and the
> protocol surface can still move until 1.0. Full terms in
> [LICENSE](LICENSE) (MIT + NOTICE).

**The first IRCv3.2 implementation in Blood.** A strict IRC protocol core
plus a minimal native IRC server, written in 100% Blood — no C, no external
IRC code. Property-tested, benchmarked, and run by an automated daily
benchmark loop.

## Quick start

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"

git clone https://git.btoven.net/Collide/ichor.git && cd ichor   # self-hosted origin
# mirror: git clone https://github.com/Collide/ichor.git && cd ichor
make gates        # check + test + lint — full suite in <2 s
make demo         # parse → canonical roundtrip example
make smoke-ircd   # E2E: boots the server, drives a raw client, asserts every reply
make lab-up       # server + web client up → http://127.0.0.1:34242
make health       # one-shot snapshot: gates + coverage + ledger + binary size
```

### Install

**From source (works today)** — the block above: get the Blood toolchain,
clone, `make gates`, `make lab-up`.

**Prebuilt binary (ships with the first release)** — binaries and a
one-line installer are attached to [Releases](https://git.btoven.net/Collide/ichor/releases)
([GitHub mirror](https://github.com/Collide/ichor/releases)):

```sh
# self-hosted origin (needs a git.btoven.net account):
curl -fsSL https://git.btoven.net/Collide/ichor/raw/branch/main/install.sh | sh
# GitHub mirror (no account):
curl -fsSL https://raw.githubusercontent.com/Collide/ichor/main/install.sh | sh
```

Until that release exists, build from source — the binary is a single
**678 KiB** file with no runtime dependencies, so "install" is just copying
`dist/ichor-ircd` next to your `PATH` and pointing a unit file at it.
Release notes will carry the SHA-256 of every artifact.

It speaks real IRC on whatever port you bind:

| Port | Protocol | What it is |
|---|---|---|
| **6667** | plaintext | the standard client port (RFC 2812) — what a real network advertises to clients |
| **6697** | TLS | the conventional TLS client port; terminate TLS in front of Ichor (nginx/stream) |
| **34122** | plaintext | the local demo this repo starts with `make lab-up` — an unprivileged port, no root needed |
| — | S2S | server linking arrives with federation (not implemented yet) |

Point any IRC client at one of those and you get the full flow:
registration, CAP negotiation, JOIN, channel state with ops/voices, PRIVMSG.

## Standards

| Spec | What we implement |
|---|---|
| **RFC 1459 / RFC 2812** | strict message parser (prefix, command, up to 15 params, trailing colons), canonical serialization with byte-exact roundtrip, the standard numerics for registration, errors, `WHO`/`WHOIS`/`NAMES`/`LIST`/`MODE` |
| **IRCv3.2 `capability-negotiation`** | `CAP LS 302`, whole-set `REQ` → ACK/NAK, `END`; only advertised caps are really implemented |
| **IRCv3.2 `message-tags`** | tags with `\s \: \r \n \\` escaping; raw CR/LF in content is rejected (RFC 2812) |
| **IRCv3.2 `server-time`**, **`echo-message`**, **`multi-prefix`** | advertised and enforced |
| **ISUPPORT (draft-brocklesby)** | `CHANTYPES`, `CHANMODES`, `PREFIX`, `STATUSMSG`, `MODES`, `NICKLEN`, `NETWORK`, `CASEMAPPING` — **always with values** (valueless tokens crash irc-framework) |
| **Deliberately not advertised** | SASL, TLS, `MONITOR`, `WHOWAS`, `TIME`, `k`/`l` modes — see [`IRCV3-COMPAT.md`](IRCV3-COMPAT.md) §3 |

We only claim what we test: [`PROTOCOL-COVERAGE.md`](PROTOCOL-COVERAGE.md)
maps every implemented command to its test.

## What's implemented (M2b — functional network)

- **Parser / serializer** (`protocol.blood`): RFC 1459/2812 messages with
  IRCv3.2 **message-tags** (escapes `\s \: \r \n \\`), strict command
  validation, 15-param limit, canonical serialization (byte-exact roundtrip).
- **CAP negotiation** (`caps.blood`): `LS302` / `REQ` → ACK/NAK / `END`.
  Advertises only what is really implemented: `multi-prefix`,
  `echo-message`, `message-tags`, `server-time`.
- **Server dispatch** (`server.blood`): registration (`001-005` + MOTD),
  `PING/PONG`, `JOIN`/`PART`/`QUIT`/`NICK` with **real broadcast** between
  clients, `PRIVMSG`/`NOTICE`, `WHOIS` (`311/319/301/317/318`), `WHO`,
  `NAMES`, `LIST`, `TOPIC`, `AWAY`, `INVITE`, `KICK`, `ISON`, `USERHOST`,
  `VERSION`/`ADMIN`/`INFO`/`STATS`, and the error numerics
  (`401/403/404/421/431/432/433/441/442/451/461/472/473/481/482`).
  **Channel state is real**: first joiner gets `+o`, `+o/+v` changes,
  enforced `+n/+m/+i/+t`, topic with lock, kick with permissions, `@/+`
  prefixes in `353`/`NAMES`/`WHO`/`WHOIS`. The whole state machine is
  **pure — tested without sockets**.
- **Network layer** (`ircd.blood`): `tcp_listen` + non-blocking accept,
  per-connection line framing, linear-fd discipline (`defer close_quiet`).

## Milestones

| | What it means |
|---|---|
| **M0** | package scaffold, gates green |
| **M1** | IRCv3.2 protocol core: parser + serializer + property tests |
| **M2a** | native server speaking to one client at a time |
| **M2b** ← | **functional network**: non-blocking event loop, several clients connected at once, real broadcast (`JOIN`/`PART`/`QUIT`/`NICK`/`PRIVMSG` reach everyone in the channel), channel state with ops/voices, and a web client end-to-end. **This is where 0.1.0 sits.** |
| **M3** | bots/agents as a Blood layer — IRC as transport for AI agents |

## Numbers (measured, 2026-12-30)

| What | Value |
|---|---|
| Binary | **678 KiB** (`dist/ichor-ircd`, 694,688 bytes) |
| Build | **1.3 s warm · 7.1 s cold** (`blood build`) |
| Gates (check + test + lint) | **< 1 s** — `make gates` |
| Test suite | **107 tests, 0 failures** (50 of them generated by a free model and merged after review) |
| Microbenchmarks | parse **427–505 ns** · format **84–100 ns** · hostile-input reject **24–28 ns** · full roundtrip **773–780 ns** per message |
| Adversarial corpus | **238** UnrealIRCd libFuzzer (CVE-class) inputs → **0 traps**; property fuzz up to 4096 seeds (daily cron) |
| Deploy | **idempotent** — second run reports `changed=0`; one `make lab-up` brings the ircd + a theLounge instance up in **seconds** |
| E2E | raw-socket smoke with a real client handshake (registration → join → two clients chatting) |

Why those numbers matter: the binary is small enough to ship to a mesh node,
the build is fast enough to iterate on a laptop, and the reject path is
measured because hostile input is what breaks C ircds.

- **Corpus gate:** the 238-input libFuzzer corpus of **UnrealIRCd** (the
  hostile inputs used to hunt CVEs in C ircds) runs clean against our parser:
  `238 lines · 0 traps` (`make corpus`).
- **Property testing found a bug crash-fuzzing cannot see:** a framing
  non-idempotence (raw `\r` inside a parameter) — found by the automated
  benchmark run in <1 s of CPU, fixed with a strict `RawEol` reject
  (RFC 2812) — the story behind that fix is written up in our internal
  case notes; what matters here is that the gate now runs clean.

## Capacity — projection from the measurements ⚠️

Not a benchmark yet: these are **projections from the measured protocol
cost**, with the arithmetic shown so you can argue with them. The real burst
benchmark (N clients × M channels) is on the roadmap.

| Question | Projection | How |
|---|---|---|
| Messages/s,1 core | **~50–100k** | measured roundtrip **0.78 µs** of protocol work → ~1.3M msg/s ceiling, minus an assumed **10–20×** for socket I/O, line framing and broadcast fan-out |
| Messages/s, 2-core node | **~100–200k** | same ×2 (the event loop is single-threaded today) |
| Concurrent chatty users (≈1 msg/s each) | **~50k of protocol headroom per core** | 50–100k msg/s ÷ 1 msg/s/user — connection memory is **not measured yet** |
| Nodes per host | **tens** | 678 KiB binary, no runtime dependencies → one per container on a mesh node |
| Deploy or restart a node | **seconds** | `make lab-up`; the deploy is idempotent (second run reports `changed=0`) |

Rounded up on purpose: an order of magnitude to design against, not a
promise. Everything actually measured is in the table above.

## What clients need vs what we promise

[`PROTOCOL-COVERAGE.md`](PROTOCOL-COVERAGE.md) maps **every implemented command to the test that
proves it**, with the inventory extracted from UnrealIRCd's own sources
(`make coverage`). [`IRCV3-COMPAT.md`](IRCV3-COMPAT.md) is the honest gap list against what
TheLounge, Halloy and Obby actually send. We only claim what we test.

## Roadmap

- **M3:** bots/agents as Blood `service`/`layer` — IRC as the transport for
  the new world of AI agents.
- **Federation:** S2S linking and mesh onboarding — the protocol is the
  contract, so other networks can link without asking us.
- **Not yet (and not advertised):** SASL, TLS (terminate externally today),
  `MONITOR`/`WHOWAS`/`TIME`, `k`/`l` channel modes, ban lists you can set.
  See [`IRCV3-COMPAT.md`](IRCV3-COMPAT.md) §3 for the prioritised list.

## Repository layout

| File | Role |
|---|---|
| `protocol.blood` | IRC/IRCv3.2 parser + serializer (pure) |
| `caps.blood` | CAP negotiation state machine (pure) |
| `server.blood` | per-connection dispatch + numerics + channel state (pure) |
| `ircd.blood` | TCP server (the only file that touches sockets) |
| [`scripts/`](scripts) · [`bench.blood`](bench.blood) | `bench.sh` (ledger), `smoke_ircd.py` (E2E), `client_probe.py` (usage sweep), `deploy.sh`, `coverage_inventory.py` (`make coverage`), microbenchmarks (ns/op) |
| `irc_ops_tests.blood` · `irc_*_tests.blood` · `testkit_tests.blood` | protocol test suite (107 tests) |
| [`PROTOCOL-COVERAGE.md`](PROTOCOL-COVERAGE.md) | what we promise ↔ the test that proves it (regenerate: `make coverage`) |
| [`IRCV3-COMPAT.md`](IRCV3-COMPAT.md) | spec status + what TheLounge/Halloy/Obby need + gap list |
| [`benchmarks/ledger.jsonl`](benchmarks/ledger.jsonl) · [`CHANGELOG.md`](CHANGELOG.md) | raw benchmark rows (one JSON per run), and what changed |

## License

MIT — see [LICENSE](LICENSE).
