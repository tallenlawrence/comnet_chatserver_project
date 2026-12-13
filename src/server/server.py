import asyncio
import json
import socket
import sys
from pathlib import Path

from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration
from cryptography import x509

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
    cert = x509.load_pem_x509_certificate((CERT_DIR / "cert.pem").read_bytes())
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        ips = [str(ip) for ip in san.get_values_for_type(x509.IPAddress)]
    except x509.ExtensionNotFound:
        ips = []
    try:
        ip = get_local_ipv4()
    except OSError:
        ip = None
    print("Listening on all IPv4 interfaces (UDP 4433).", flush=True)
    if ip:
        print(f"Detected IPv4 address: {ip}", flush=True)
    else:
        print("Could not detect the LAN address. Check the host's network settings.", flush=True)
    print(f"Certificate IP addresses: {', '.join(ips) or 'none'}", flush=True)
    if ip and ip not in ips:
        print(f"Warning: cert.pem lists {', '.join(ips)}, not {ip}", flush=True)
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
