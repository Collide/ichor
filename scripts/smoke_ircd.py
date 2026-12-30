#!/usr/bin/env python3
"""Smoke E2E del bloodline-ircd: cliente IRC crudo contra 127.0.0.1:34122."""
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

print("== 1. CAP LS302 + NICK/USER + CAP END (registro) ==")
send("CAP LS302")
send("NICK ada")
send("USER ada 0 * :Ada Lovelace")
send("CAP END")
reg = recv_all(2.5)
assert any(" 001 " in l for l in reg), f"sin 001: {reg}"
assert any("CAP * LS" in l for l in reg), "sin CAP LS"
assert any(" 005 " in l for l in reg), "sin 005 ISUPPORT"

print("== 2. PING -> PONG ==")
send("PING :lag123")
pong = recv_all(1.5)
assert any(l.startswith("PONG") and "lag123" in l for l in pong), f"sin PONG: {pong}"

print("== 3. JOIN #bloodline ==")
send("JOIN #bloodline")
jo = recv_all(1.5)
assert any("JOIN" in l for l in jo), f"sin JOIN: {jo}"
assert any(" 353 " in l for l in jo), "sin 353"
assert any(" 366 " in l for l in jo), "sin 366"

print("== 4. PRIVMSG sin echo-message (no debe eco) ==")
send("PRIVMSG #bloodline :hola sin eco")
noeco = recv_all(1.0)
assert not any("hola sin eco" in l for l in noeco), f"eco inesperado: {noeco}"

print("== 5. CAP REQ echo-message + PRIVMSG con eco ==")
send("CAP REQ :echo-message")
ack = recv_all(1.0)
assert any("ACK" in l and "echo-message" in l for l in ack), f"sin ACK: {ack}"
send("PRIVMSG #bloodline :hola con eco")
eco = recv_all(1.5)
assert any("hola con eco" in l for l in eco), f"sin eco: {eco}"

print("== 6. PRIVMSG a nick inexistente -> 401 ==")
send("PRIVMSG ghost :hola")
n401 = recv_all(1.0)
assert any(" 401 " in l for l in n401), f"sin 401: {n401}"

print("== 7. WHOIS self ==")
send("WHOIS ada")
w = recv_all(1.5)
assert any(" 311 " in l for l in w), f"sin 311: {w}"
assert any(" 318 " in l for l in w), "sin 318"

print("== 8. QUIT ==")
send("QUIT :bye")
try:
    recv_all(1.0)
except Exception:
    pass
s.close()
print("\nSMOKE E2E: TODO OK ✅")
