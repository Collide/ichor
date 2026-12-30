# IRCv3 + client compatibility matrix — `ichor`

> Machine-readable companion planned in `BLOODLINE-012` (`conformance-irc.json`).
> Sources verified **2026-12-30**: live `ircv3.net`, and the `main` branches of
> thelounge/thelounge, kiwiirc/irc-framework, squidowl/halloy and
> ObsidianIRC/ObsidianIRC (client name **Obby**).
> Status of this file = **contract draft**: what we promise, what we lag on.

## 0. Where the specs live now (read this first)

- **`ircv3.com` no longer serves the specs** — it redirects to an IRC Atlas
  support-by-network page. Use **<https://ircv3.net>** (index:
  <https://ircv3.net/irc/index.html>).
- There are **no versioned bundles anymore** ("released when they are stable").
  A spec is *stable* unless its front-matter says `work-in-progress: true` in
  [ircv3/ircv3-specifications](https://github.com/ircv3/ircv3-specifications).
  **WIP specs must be advertised with the `draft/` prefix** (`draft/chathistory`,
  `draft/multiline`, `draft/extended-isupport`, …).
- `reply-code-errormessages` is **gone** (404 on ircv3.net, absent from the
  repo) → use **standard-replies** (`FAIL`/`NOTE`/`WARN`).
- ISUPPORT: <https://datatracker.ietf.org/doc/html/draft-brocklesby-irc-isupport-03> ·
  connection registration / numerics: <https://modern.ircdocs.horse/>

## 1. What we advertise today (`005` + CAP)

```
005: AUTHMSG=0 CHANTYPES=# PREFIX=(ov)@+ NETWORK=Ichor CASEMAPPING=ascii MSGTAGS
CAP LS: multi-prefix echo-message message-tags server-time
```

| Piece | State | Note |
|---|---|---|
| `CAP LS 302` + `REQ` whole-set ACK/NAK | ✅ | `caps.blood` LS/REQ/END machine |
| `message-tags`, `server-time`, `echo-message`, `multi-prefix` | ✅ advertised | implemented |
| `batch`, `labeled-response`, `cap-notify`, `userhost-in-names`, `whox` | ❌ not advertised | gaps below |
| `001–005` + `375/372/376` MOTD | ✅ | Halloy blocks joins until `376`/`422` |
| `353/366` after every JOIN · `352/315` for every `WHO` | ✅ | a missing `315` stalls TheLounge's WHO queue forever |
| `311/313/317/318` WHOIS · `324/329` MODE · `321/322/323` LIST | ✅ | |
| `331` (no topic) / `332` (topic set) | ✅ | `333` (set-by/at) still open: no form clock in the runtime yet |
| `431/432/433/451/461/401/411/442` errors | ✅ | |

## 2. Client requirements (what they actually send)

### TheLounge v4 (`4.6.0-pre.2`, irc-framework `807fa50`)
`CAP LS 302` → `NICK` → `USER` → `CAP REQ` (intersection with our `LS`) →
`CAP END` → `PING <ms>` (server-time sync) → on registered: **`AWAY`**,
joins 1 s apart, `MONITOR + …` *only if* the `MONITOR` token is present →
on own JOIN: `WHO #chan` (or `%tcuhsnfdaor,<tok>` if we advertise `WHOX`) →
periodic `PING` (30 s).
Uses: `PREFIX`, `CHANTYPES`, `CHANMODES`, `STATUSMSG`, `CASEMAPPING`, `NETWORK`,
`MONITOR`, `WHOX`.
Breakage: no `353/366` → empty member list (silent) · no `352/315` → WHO queue
stalls forever · no `332/333` → no topic · no `318` → `/whois` never finishes ·
**bare valueless `CHANTYPES`/`CHANMODES`/`STATUSMSG` tokens in `005` crash
irc-framework** (`.split()` on `true`) → always send values.
Does **not** use `ISON`/`USERHOST`.

### Halloy (`2026.10.1`)
`CAP LS 302` → `NICK` → `USER` → grouped `CAP REQ` → `CAP END` (also on NAK or
timeout → `log::warn!("capabilities not acknowledged")`) → **waits for `376`
or `422`** before joining channels and sending `MONITOR +` → WHO poll per
channel on join → periodic `PING`.
ISUPPORT read: `CASEMAPPING CHANMODES CHANTYPES PREFIX STATUSMSG MONITOR
TARGMAX WHOX SAFELIST BOT ELIST KNOCK MSGREFTYPES UTF8ONLY` — all have safe
defaults (degraded, not fatal).
Hard requirements: `376`/`422`, `353/366`, `352/315`, `318`, `324`.

### Obby (ObsidianIRC → `obbyworld/obby`, client v0.4.3)
Not an Obsidian.md plugin — a modern IRC client (Tauri) around IRCv3 plus its
own extensions, shipped with ObbyIRCd.
`CAP LS 302` → `CAP REQ` (batched, intersection, 5 s CAP timeout → forced
`CAP END`) → `NICK`/`USER` → `CAP END` → `ISUPPORT` command **only if we ACK
`draft/extended-isupport` (so: don't ACK it)** → joins → `WHO #chan %cuhnfaro`
(builds its own member list; it REQs `no-implicit-names`, ACK only if we really
suppress `353`) → `MONITOR +` for pinned users.
Reads: `NETWORK PREFIX CHANMODES BOT FAVICON/ICON ELIST FILEHOST VAPID`;
degrades gracefully, relies on WHOX-style replies plus
`labeled-response` + `echo-message` for own-message correlation.

## 3. GAPS (prioritized)

| Pri | Item | Why | Spec | Status |
|---|---|---|---|---|
| **P0** | `AWAY` (accept + `305`/`306` + `G`/`A` in WHO) | **TheLounge sends `AWAY` right after registration → was `421`** | modern.ircdocs.horse/#away-message | ✅ 2026-12-30 (+ `301` in WHOIS) |
| **P0** | `TAGMSG` → no-op (never `421`) | we ACK `message-tags`, so clients emit `TAGMSG` (typing) | ircv3.net/specs/client-tags/typing | ✅ 2026-12-30 |
| **P0** | `005` `CHANMODES` + `STATUSMSG` + `MODES` + `NICKLEN` | clients read them; **valueless tokens crash irc-framework** | draft-brocklesby-irc-isupport-03 | ✅ 2026-12-30 (`CHANMODES=,,,imnt` = only what we enforce) |
| **P1** | `MONITOR` (+ token `MONITOR`, numerics `730–734`) | presence for TheLounge/Halloy/Obby; advertise only once implemented | ircv3.net/specs/extensions/monitor | ⬜ open (clients only send it if we advertise) |
| **P1** | `ISON` (`303`) · `USERHOST` (`302`) | cheap; some clients/tools still use them | modern.ircdocs.horse | ✅ 2026-12-30 |
| **P1** | `VERSION`/`ADMIN`/`INFO`/`STATS` informational replies | clients send them on demand; `421` looks broken | modern.ircdocs.horse | ✅ 2026-12-30 (`TIME` still open — no form clock) |
| **P1** | topic `332` (+ `333` set-by/at) | silent failure without `332` | modern.ircdocs.horse/#topic-message | ✅ `332` + lock `+t` · ⬜ `333` |
| **P1** | `KICK` + `INVITE` (+ `403`/`473`/`482`) | moderation baseline for any real channel | modern.ircdocs.horse | ✅ 2026-12-30 (real kick with ops, invite-only enforced) |
| **P1** | `away-notify`, `invite-notify`, `setname`, `standard-replies` | requested by all/most; small server-side cost | ircv3.net/specs/extensions/standard-replies | ⬜ open |
| **P1** | `labeled-response` (needs batch) | Halloy requests it; label correlation for responses | ircv3.net/specs/extensions/labeled-response | ⬜ open |
| **P1** | `n`/`m`/`i` enforcement (`404`/`473`) | advertising a mode without enforcing it is a lie | modern.ircdocs.horse | ✅ 2026-12-30 |
| **P2** | SASL `PLAIN` (`sasl=PLAIN`) | expected on modern servers; all three REQ it | ircv3.net/specs/extensions/sasl-3.2 |
| **P2** | `WHOX` token + `354` | clients switch WHO format the moment we advertise it | ircv3.net/specs/extensions/whox |
| **P2** | `draft/chathistory` + `draft/event-playback` (WIP names!) | history for Obby/Halloy | ircv3.net/specs/extensions/chathistory |
| **P2** | `batch`, `cap-notify` (`CAP NEW`/`DEL` — implicit with `LS 302`) | foundation for the rest | ircv3.net/specs/extensions/capability-negotiation |
| **P2** | `no-implicit-names`, `message-ids` (`msgid`), `bot-mode`, `typing`/`reply`/`react` relay | polish; rides on `message-tags` + `batch` | ircv3.net/specs/extensions/message-ids |
| **P3** | `sts`, `utf8-only`, `TARGMAX`, `draft/extended-isupport` | nice-to-have; **never ACK `draft/extended-isupport`** | ircv3.net/specs/extensions/sts |

**Rule (BLOODLINE-021 guardrail):** ACK only what we really implement — a
wrong ACK is worse than a missing capability (wrong member lists, stalled WHO
queues, duplicated echoes).

## 4. Verification harness

- `python3 scripts/client_probe.py <host> <port>` — handshake + battery of
  commands real clients send; prints every `4xx/5xx` and every silent command.
  Kept as the manual sweep behind **BLOODLINE-025**.
- `make smoke-ircd` — E2E flow of a real registration (35 tests in `server.blood`
  cover the numerics; the new commands added by BLOODLINE-025 each get a test).
