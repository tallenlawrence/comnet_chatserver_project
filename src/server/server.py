import asyncio
from pathlib import Path

from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"


async def main():
    config = QuicConfiguration(is_client=False, alpn_protocols=["comnet-chat"])
    config.load_cert_chain(CERT_DIR / "cert.pem", CERT_DIR / "key.pem")

    host = "172.17.7.81"
    server = await serve(host, 4433, configuration=config)
    print(f"Listening on {host}:4433 (UDP)", flush=True)
    print("Listening on 127.0.0.1:4433 (UDP)", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        server.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass