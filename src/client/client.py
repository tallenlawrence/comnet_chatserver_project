import asyncio
from pathlib import Path

from aioquic.asyncio import connect
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"


async def main():
    config = QuicConfiguration(is_client=True, alpn_protocols=["comnet-chat"])
    config.load_verify_locations(cafile=str(CERT_DIR / "cert.pem"))

    host = "172.17.57.163"
    async with connect(host, 4433, configuration=config) as connection:
        print(f"Connected to {host}:4433. Press Ctrl+C to disconnect.", flush=True)
        await connection.wait_closed()

async def connect_to_server(host):
    config = QuicConfiguration(
        is_client=True,
        alpn_protocols=["comnet-chat"],
        server_name="localhost"  # Matches DNSPattern(b'localhost') in cert.pem
    )
    config.load_verify_locations(cafile=str(CERT_DIR / "cert.pem"))

    async with connect(host, 4433, configuration=config) as connection:
        print(f"Connected to {host}:4433. Press Ctrl+C to disconnect.", flush=True)
        await connection.wait_closed()
        

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass