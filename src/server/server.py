import asyncio
import json
import socket
import sys
from pathlib import Path

from cryptography import x509
from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"
clients = {}  # name -> (writer, public_key)
tasks = set()  # keeps handler tasks from being garbage collected


def send(writer, msg):
    writer.write((json.dumps(msg) + "\n").encode())


def broadcast(msg):
    for writer, _ in list(clients.values()):
        send(writer, msg)


def send_users():
    broadcast({"type": "users", "users": {n: k for n, (_, k) in clients.items()}})


async def handle(reader, writer):
    name = None
    try:
        hello = json.loads(await reader.readline())
        if hello["name"] in clients:
            send(writer, {"type": "server", "body": "Name already taken"})
            writer.write_eof()
            return
        name = hello["name"]
        clients[name] = (writer, hello["key"])
        print(f"{name} joined", flush=True)
        send_users()
        while line := await reader.readline():
            msg = json.loads(line)
            if msg["type"] == "public":
                print(f"{name}: {msg['body']}", flush=True)
                broadcast({"type": "public", "from": name, "body": msg["body"]})
            elif msg["type"] == "dm" and msg["to"] in clients:
                msg["from"] = name  # don't trust the sender's claim
                send(clients[msg["to"]][0], msg)  # body stays encrypted
    except ConnectionError:
        pass  # client disconnected or timed out
    except (ValueError, KeyError, TypeError) as e:
        print(f"Bad message from {name}: {e}", flush=True)
    finally:
        if name:
            clients.pop(name, None)
            print(f"{name} left", flush=True)
            send_users()


def on_stream(reader, writer):
    task = asyncio.create_task(handle(reader, writer))
    tasks.add(task)
    task.add_done_callback(tasks.discard)


async def console():  # lines from the server GUI (or terminal) arrive on stdin
    while line := await asyncio.to_thread(sys.stdin.readline):
        if text := line.strip():
            broadcast({"type": "server", "body": text})


def get_local_ipv4():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Does not actually send data; just determines the outbound interface
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]


async def main():
    config = QuicConfiguration(is_client=False, alpn_protocols=["comnet-chat"])
    config.idle_timeout = 10.0
    config.load_cert_chain(CERT_DIR / "cert.pem", CERT_DIR / "key.pem")

    server = await serve("0.0.0.0", 4433, configuration=config, stream_handler=on_stream)
    print(f"Listening on {get_local_ipv4()}:4433 and 127.0.0.1:4433 (UDP)", flush=True)
    cert = x509.load_pem_x509_certificate(
    (CERT_DIR / "cert.pem").read_bytes()
    )

    san = cert.extensions.get_extension_for_class(
        x509.SubjectAlternativeName
    ).value

    ips = san.get_values_for_type(x509.IPAddress)

    host = next(
        (str(ip) for ip in ips if not ip.is_loopback),
        "127.0.0.1"
    )
    server = await serve(host, 4433, configuration=config)
    print(f"Listening on {host}:4433 (UDP)", flush=True)
    print("Listening on 127.0.0.1:4433 (UDP)", flush=True)
    try:
        await console()  # returns when stdin closes (the GUI's Stop button)
    finally:
        server.close()  # tells every client we're shutting down
        await asyncio.sleep(0.2)  # let those packets go out


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
