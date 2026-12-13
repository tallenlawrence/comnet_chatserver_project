import asyncio
import json
import threading
from pathlib import Path

from aioquic.asyncio import connect
from aioquic.quic.configuration import QuicConfiguration
from nacl.encoding import Base64Encoder
from nacl.public import Box, PrivateKey, PublicKey

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"
CA_CERT = Path(__file__).resolve().with_name("ca.pem")

class ChatClient:
    def __init__(self, inbox):
        self.inbox = inbox  # queue read by the GUI
        self.key = PrivateKey.generate()
        self.peers = {}
        self.writer = None
        self.connection = None
        self.busy = False
        self.loop = asyncio.new_event_loop()  # one loop that stays alive
        threading.Thread(target=self.loop.run_forever, daemon=True).start()

    def connect(self, host, name):
        asyncio.run_coroutine_threadsafe(self._run(host, name), self.loop)

    def close(self):
        """Tell the server we're leaving, so it doesn't wait for the timeout."""
        async def _close():
            if self.connection:
                self.connection.close()
                await self.connection.wait_closed()
        try:
            asyncio.run_coroutine_threadsafe(_close(), self.loop).result(timeout=1)
        except TimeoutError:
            pass

    def send_dm(self, to, text):
        if not self.writer or to not in self.peers:
            self.inbox.put(f"Can't message {to}: not connected or not online")
            return
        body = Box(self.key, self.peers[to]).encrypt(text.encode(), encoder=Base64Encoder)
        msg = {"type": "dm", "to": to, "body": body.decode()}
        self.loop.call_soon_threadsafe(self._send, msg)
        self.inbox.put(f"To {to}: {text}")

    def send_public(self, text):
        if not self.writer:
            self.inbox.put("Not connected")
            return
        self.loop.call_soon_threadsafe(self._send, {"type": "public", "body": text})

    def _send(self, msg):
        if self.writer:
            self.writer.write((json.dumps(msg) + "\n").encode())

    async def _keepalive(self, connection):
        while True:  # keeps a quiet but healthy connection from timing out
            await asyncio.sleep(3)
            await connection.ping()

    async def _run(self, host, name):
        if self.busy:
            return
        self.busy = True
        config = QuicConfiguration(is_client=True, alpn_protocols=["comnet-chat"])
        config.idle_timeout = 10.0
        if CA_CERT.exists():  # the server's certificate must list the IP you type
            config.load_verify_locations(cafile=str(CA_CERT))
        else:  # self-signed certificate made out to "localhost"
            config.server_name = "localhost"
            config.load_verify_locations(cafile=str(CERT_DIR / "cert.pem"))
        try:
            async with connect(host, 4433, configuration=config) as connection:
                self.connection = connection
                reader, self.writer = await connection.create_stream()
                key = self.key.public_key.encode(Base64Encoder).decode()
                self._send({"type": "register", "name": name, "key": key})
                await connection.ping()  # wait until the server answers
                self.inbox.put(f"Connected to {host}")
                self.inbox.put(("status", f"Connected to {host}"))
                self.inbox.put(("connect_btn", "Disconnect"))
                pinger = asyncio.create_task(self._keepalive(connection))
                try:
                    while line := await reader.readline():
                        self._handle(json.loads(line))
                finally:
                    pinger.cancel()
            self.inbox.put("Disconnected")
        except ConnectionError as e:
            if str(e) == "Connection closed":
                self.inbox.put("Disconnected")
            else:
                self.inbox.put(f"Connection error: {e!r}")
                
        except Exception as e:
            self.inbox.put(f"Connection error: {e!r}")
        finally:
            self.writer = None
            self.connection = None
            self.inbox.put(("status", "Not connected"))
            self.inbox.put(("connect_btn", "Connect"))
            self.peers = {}
            self.busy = False

    def _handle(self, msg):
        if msg["type"] == "users":
            self.peers = {n: PublicKey(k.encode(), Base64Encoder) for n, k in msg["users"].items()}
            self.inbox.put("Online: " + ", ".join(self.peers))
        elif msg["type"] == "dm":
            box = Box(self.key, self.peers[msg["from"]])
            text = box.decrypt(msg["body"].encode(), encoder=Base64Encoder).decode()
            self.inbox.put(f"{msg['from']} (private): {text}")
        elif msg["type"] == "public":
            self.inbox.put(f"{msg['from']}: {msg['body']}")
        elif msg["type"] == "server":
            self.inbox.put(f"<SERVER>: {msg['body']}")
