import asyncio
from pathlib import Path

from aioquic.asyncio import connect
from aioquic.quic.configuration import QuicConfiguration

CA_CERT = Path(__file__).resolve().with_name("ca.pem")

async def main():
    config = QuicConfiguration(is_client=True, alpn_protocols=["comnet-chat"])
    config.load_verify_locations(cafile=str(CA_CERT))

    host = input("Server IPv4 address: ").strip()
    async with connect(host, 4433, configuration=config) as connection:
        print(f"Connected to {host}:4433. Press Ctrl+C to disconnect.", flush=True)
        await connection.wait_closed()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass