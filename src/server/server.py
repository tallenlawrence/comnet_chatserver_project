import asyncio
import socket
from pathlib import Path

from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"


async def main():
    config = QuicConfiguration(is_client=False, alpn_protocols=["comnet-chat"])
    config.load_cert_chain(CERT_DIR / "cert.pem", CERT_DIR / "key.pem")

    

    host = get_local_ipv4()
    server = await serve(host, 4433, configuration=config)
    print(f"Listening on {host}:4433 (UDP)", flush=True)
    print("Listening on 127.0.0.1:4433 (UDP)", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        server.close()

def get_local_ipv4():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Does not actually send data; just determines the outbound interface
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]

print(get_local_ipv4())

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass