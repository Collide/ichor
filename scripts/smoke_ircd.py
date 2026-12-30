#!/usr/bin/env python3
"""Smoke E2E for the bloodline-ircd: raw IRC client against 127.0.0.1:34122."""
import socket, time, sys

PORT = 34122
s = socket.create_connection(("127.0.0.1", PORT), timeout=5)
s.settimeout(3.0)

def send(line):
    s.sendall(line.encode() + b"\r\n")
    print(f"  >> {line}")

def recv_all(deadline=2.0):
    out = []
    end = time.time() + deadline
    while time.time() < end:
        try:
            s.settimeout(max(0.1, end - time.time()))
            data = s.recv(65536)
            if not data:
                break
            for l in data.decode(errors="replace").split("\r\n"):
                if l:
                    out.append(l)
                    print(f"  << {l}")
        except socket.timeout:
            break
    return out

print("== 1. CAP LS302 + NICK/USER + CAP END (registration) ==")
send("CAP LS302")
send("NICK ada")
send("USER ada 0 * :Ada Lovelace")
send("CAP END")
reg = recv_all(2.5)
assert any(" 001 " in l for l in reg), f"no 001: {reg}"
assert any("CAP * LS" in l for l in reg), "no CAP LS"
assert any(" 005 " in l for l in reg), "no 005 ISUPPORT"

print("== 2. PING -> PONG ==")
send("PING :lag123")
pong = recv_all(1.5)
assert any(l.startswith("PONG") and "lag123" in l for l in pong), f"no PONG: {pong}"

print("== 3. JOIN #ichor ==")
send("JOIN #ichor")
jo = recv_all(1.5)
assert any("JOIN" in l for l in jo), f"no JOIN: {jo}"
assert any(" 353 " in l for l in jo), "no 353"
assert any(" 366 " in l for l in jo), "no 366"

print("== 4. PRIVMSG to the channel: the sender sees it via membership (standard) ==")
send("PRIVMSG #ichor :hello to me")
noeco = recv_all(1.0)
assert any("hello to me" in l for l in noeco), f"no membership echo: {noeco}"

print("== 5. CAP REQ echo-message + PRIVMSG with echo ==")
send("CAP REQ :echo-message")
ack = recv_all(1.0)
assert any("ACK" in l and "echo-message" in l for l in ack), f"no ACK: {ack}"
send("PRIVMSG #ichor :hello with echo")
eco = recv_all(1.5)
assert any("hello with echo" in l for l in eco), f"no echo: {eco}"

print("== 6. PRIVMSG to a nonexistent nick -> 401 ==")
send("PRIVMSG ghost :hello")
n401 = recv_all(1.0)
assert any(" 401 " in l for l in n401), f"no 401: {n401}"

print("== 7. WHOIS self ==")
send("WHOIS ada")
w = recv_all(1.5)
assert any(" 311 " in l for l in w), f"no 311: {w}"
assert any(" 318 " in l for l in w), "no 318"

print("== 8. QUIT ==")
send("QUIT :bye")
try:
    recv_all(1.0)
except Exception:
    pass
s.close()

print("== 9. TWO CLIENTS CHATTING (M2b broadcast) ==")
import time as _t

def reg(nick):
    c = socket.create_connection(("127.0.0.1", PORT), timeout=5)
    c.settimeout(3.0)
    for line in (f"NICK {nick}", f"USER {nick} 0 * :{nick} test"):
        c.sendall(line.encode() + b"\r\n")
    _t.sleep(0.6)
    try:
        c.recv(65536)
    except socket.timeout:
        pass
    return c

alice = reg("alice")
bob = reg("bob")
alice.sendall(b"JOIN #ichor\r\n")
bob.sendall(b"JOIN #ichor\r\n")
_t.sleep(0.8)
try:
    alice.recv(65536)
    bob.recv(65536)
except socket.timeout:
    pass

print("  >> alice: theLounge flow (MODE + NAMES + WHO + WHOIS cross-user)")
alice.sendall(b"MODE #ichor\r\nNAMES #ichor\r\nWHO #ichor\r\nWHOIS bob\r\n")
_t.sleep(0.8)
alice.settimeout(3.0)
flow = alice.recv(65536).decode(errors="replace")
print(f"  << {flow.strip()[:400]}")
assert "324" in flow, f"MODE without 324: {flow!r}"
assert "353" in flow and "bob" in flow, f"NAMES without a nick list: {flow!r}"
assert "352" in flow, f"WHO without 352: {flow!r}"
assert "311" in flow and "bob" in flow, f"WHOIS without 311: {flow!r}"

print("  >> alice: PRIVMSG #ichor :hello bob")
alice.sendall(b"PRIVMSG #ichor :hello bob\r\n")
_t.sleep(0.6)
bob.settimeout(3.0)
got_bob = bob.recv(65536).decode(errors="replace")
print(f"  << bob receives: {got_bob.strip()}")
assert "hello bob" in got_bob, f"bob did NOT receive the broadcast: {got_bob!r}"
assert "alice" in got_bob, f"the sender is not identified: {got_bob!r}"

print("  >> bob: PRIVMSG alice :hello alice (PM)")
bob.sendall(b"PRIVMSG alice :hello alice\r\n")
_t.sleep(0.6)
alice.settimeout(3.0)
got_alice = alice.recv(65536).decode(errors="replace")
print(f"  << alice receives: {got_alice.strip()}")
assert "hello alice" in got_alice, f"alice did NOT receive the PM: {got_alice!r}"

print("  >> bob: PART #ichor")
bob.sendall(b"PART #ichor\r\n")
_t.sleep(0.6)
alice.settimeout(3.0)
got_part = alice.recv(65536).decode(errors="replace")
print(f"  << alice sees the PART: {got_part.strip()}")
assert "PART" in got_part and "bob" in got_part, f"alice did NOT see the PART: {got_part!r}"

alice.sendall(b"QUIT :bye\r\n")
bob.sendall(b"QUIT :bye\r\n")
alice.close()
bob.close()
print("\nSMOKE E2E: ALL OK ✅")
