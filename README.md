# Bloodline — IRC, reborn in Blood.

**The first IRCv3.2 implementation in Blood.** A strict IRC protocol core
plus a minimal native IRC server, written in 100% Blood — no C, no external
IRC code. Property-tested, benchmarked, and run by an automated daily
benchmark loop.

> **Status:** experimental (M2a). Blood is pre-alpha and `std.crypto`/TLS is
> unaudited — this server speaks **plain TCP**; terminate TLS in front of it
> (nginx/stream). Honest limitations in [Roadmap](#roadmap).

## Quick start

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"

git clone <this-repo> && cd <this-repo>
make gates        # check + test + lint — full suite in <2 s
make demo         # parse → canonical roundtrip example
make smoke-ircd   # E2E: boots the server, drives a raw client, asserts every reply
make lab-up       # server + web client up → http://127.0.0.1:34242
```

Connect any IRC client to `127.0.0.1:34122` (no TLS) — it speaks real IRC:
registration, CAP negotiation, JOIN, PRIVMSG, WHOIS.

## It works — real transcript (excerpt of `make smoke-ircd`)

```
>> CAP LS302
<< CAP * LS :multi-prefix echo-message message-tags server-time
>> NICK ada
>> USER ada 0 * :Ada Lovelace
>> CAP END
<< :bloodline 001 ada :Welcome to the Bloodline IRC network ada!ada@bloodline
<< :bloodline 005 ada NETWORK=Bloodline ... :are supported by this server
>> JOIN #bloodline
<< :ada!ada@bloodline JOIN :#bloodline
<< :bloodline 353 ada = #bloodline :ada
<< :bloodline 366 #bloodline :End of /NAMES list.
>> CAP REQ :echo-message
<< CAP * ACK :echo-message
>> PRIVMSG #bloodline :hola con eco
<< :ada!ada@bloodline PRIVMSG #bloodline :hola con eco
```

## Numbers (median, this machine — full data in `benchmarks/ledger.jsonl`)

| Operation | Time |
|---|---|
| parse a full IRCv3.2 message (tags + prefix + params) | **~500 ns** |
| serialize back to the wire | **~100 ns** |
| reject hostile input (raw CR/LF in content) | **~30 ns** |
| full parse + format roundtrip | **~1 µs** |

- **Corpus gate:** the 238-input libFuzzer corpus of **UnrealIRCd** (the
  hostile inputs used to hunt CVEs in C ircds) runs clean against our parser:
  `238 lines · 0 traps` (`make corpus`).
- **Property testing found a bug crash-fuzzing cannot see:** a framing
  non-idempotence (raw `\r` inside a parameter) — found by the automated
  04:15 benchmark run in <1 s of CPU, fixed with a strict `RawEol` reject
  (RFC 2812). Story: [`benchmarks/POC-RAWEOL.md`](benchmarks/POC-RAWEOL.md).

## What's implemented (M2a)

- **Parser / serializer** (`protocol.blood`): RFC 1459/2812 messages with
  IRCv3.2 **message-tags** (escapes `\s \: \r \n \\`), strict command
  validation, 15-param limit, canonical serialization (byte-exact roundtrip).
- **CAP negotiation** (`caps.blood`): `LS302` / `REQ` → ACK/NAK / `END`.
  Advertises only what is really implemented: `multi-prefix`,
  `echo-message`, `message-tags`, `server-time`.
- **Server dispatch** (`server.blood`): registration (NICK/USER → `001-005`
  + MOTD), `PING/PONG`, `JOIN` (`331/353/366`), `PRIVMSG` with
  `echo-message` gating, `WHOIS`, and the error numerics
  (`401/421/431/432/451/461`). The whole state machine is **pure — tested
  without sockets**.
- **Network layer** (`ircd.blood`): `tcp_listen` + non-blocking accept,
  per-connection line framing, linear-fd discipline (`defer close_quiet`).

## Roadmap

- **M2b:** concurrent connections + real broadcast between clients
  (`Shared<Mutex<Server>>`), `PART`/`MODE`, a theLounge end-to-end run
  (today M2a serves one client at a time by design — `fork` cannot capture
  linear fds).
- **M3:** bots/agents as Blood `service`/`layer` — IRC as the transport for
  the new world of AI agents.
- **Federation:** S2S linking and mesh onboarding (research in
  `RESEARCH.md`), benchmark backlog in `BENCHMARKS.md`.
- **Not yet:** SASL (not advertised), TLS (terminate externally), M2b
  broadcast.

## Repository layout

| File | Role |
|---|---|
| `protocol.blood` | IRC/IRCv3.2 parser + serializer (pure) |
| `caps.blood` | CAP negotiation state machine (pure) |
| `server.blood` | per-connection dispatch + numerics (pure) |
| `ircd.blood` | TCP server (the only file that touches sockets) |
| `bench.blood` | `blood bench` microbenchmarks (ns/op) |
| `scripts/` | `bench.sh` (ledger), `smoke_ircd.py` (E2E) |
| `BENCHMARKS.md` · `RESEARCH.md` · `DEPLOY.md` · `GTM-ANGLES.md` | plan, evidence and strategy |

## License

MIT — see [LICENSE](LICENSE).
