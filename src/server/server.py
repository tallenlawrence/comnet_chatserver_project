import asyncio
from pathlib import Path

from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"


async def main():
    config = QuicConfiguration(is_client=False, alpn_protocols=["comnet-chat"])
    config.load_cert_chain(CERT_DIR / "cert.pem", CERT_DIR / "key.pem")

    server = await serve("127.0.0.1", 4433, configuration=config)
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