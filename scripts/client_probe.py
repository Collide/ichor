#!/usr/bin/env python3
"""Barrido de errores de USO — BLOODLINE-025.

Manda el handshake + bateria de comandos que mandan clientes reales
(theLounge / irc-framework, Halloy) y reporta:
  - 421 unknown command
  - cualquier 4xx/5xx
  - respuestas ausentes (timeout) por comando esperado
"""
import socket
import sys
import time

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 34122

BATTERY = [
    # (descripcion, comando)
    ("ISUPPORT/MODE propio", "MODE probeuser"),
    ("ISON", "ISON probeuser"),
    ("USERHOST", "USERHOST probeuser"),
    ("WHO propio", "WHO probeuser"),
    ("WHO canal", "WHO #ichor"),
    ("TOPIC get", "TOPIC #ichor"),
    ("NAMES", "NAMES #ichor"),
    ("LIST", "LIST"),
    ("USERHOST otro", "USERHOST bloodguest"),
    ("MONITOR +", "MONITOR + probeuser"),
    ("MONITOR list", "MONITOR"),
    ("CHATHISTORY", "CHATHISTORY BEFORE #ichor 10"),
    ("TAGMSG", "TAGMSG #ichor"),
    ("STATS", "STATS m"),
    ("VERSION", "VERSION"),
    ("TIME", "TIME"),
    ("ADMIN", "ADMIN"),
    ("INFO", "INFO"),
    ("RULES", "RULES"),
    ("WALLOPS", "WALLOPS hola"),
    ("KNOCK", "KNOCK #ichor"),
    ("WHOCHANNELS", "WHOCHANNELS"),
    ("USERIP", "USERIP probeuser"),
    ("SETNAME", "SETNAME :nuevo nombre"),
    ("AWAY", "AWAY"),
    ("PONG", "PONG :x"),
    ("OPER", "OPER probeuser x"),
    ("CONNECT", "CONNECT ichor"),
    ("REHASH", "REHASH"),
    ("die", "DIE"),
    ("PRIVMSG sin target", "PRIVMSG"),
    ("NOTICE a canal", "NOTICE #ichor :hola"),
    ("INVITE", "INVITE bloodguest #ichor"),
    ("KICK", "KICK #ichor bloodguest :x"),
    ("NICK invalido", "NICK 1bad"),
    ("CAP LS pre-reg", "CAP LS 302"),
]


def recv_all(sock, wait=0.6):
    sock.settimeout(wait)
    buf = b""
    try:
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buf += chunk
            if len(buf) > 65536:
                break
    except socket.timeout:
        pass
    return buf.decode("utf-8", "replace")


def send(sock, line):
    sock.sendall((line + "\r\n").encode())


def main():
    s = socket.create_connection((HOST, PORT), timeout=5)
    # handshake estilo theLounge / irc-framework
    send(s, "CAP LS 302")
    send(s, "NICK probeuser")
    send(s, "USER probeuser 0 * :Probe User")
    print("=== HANDSHAKE ===")
    print(recv_all(s, 1.0).rstrip())
    send(s, "CAP END")
    print("=== CAP END ===")
    print(recv_all(s, 1.0).rstrip())
    # CAP REQ de los caps que piden theLounge/Halloy
    send(s, "CAP REQ :server-time message-tags echo-message multi-prefix labeled-response batch cap-notify")
    print("=== CAP REQ ===")
    print(recv_all(s, 1.0).rstrip())

    errors = []
    for desc, cmd in BATTERY:
        send(s, cmd)
        out = recv_all(s, 0.7).strip()
        lines = [l for l in out.splitlines() if l]
        flag = ""
        for l in lines:
            parts = l.split()
            if len(parts) > 1 and parts[1].isdigit() and (parts[1].startswith("4") or parts[1].startswith("5")):
                flag = " <== " + parts[1]
                errors.append((desc, cmd, l))
            elif "Unknown command" in l:
                flag = " <== 421"
                errors.append((desc, cmd, l))
        if not lines:
            flag = " <== SIN RESPUESTA"
            errors.append((desc, cmd, "(sin respuesta)"))
        print(f"[{desc}] >> {cmd}")
        for l in lines:
            print(f"      << {l}")
        if flag:
            print(f"      {flag}")

    s.close()
    print("\n=== RESUMEN DE ERRORES (%d) ===" % len(errors))
    for desc, cmd, resp in errors:
        print(f" - {desc}: {cmd}  ->  {resp}")


if __name__ == "__main__":
    main()
