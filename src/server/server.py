import asyncio
from pathlib import Path

from cryptography import x509
from aioquic.asyncio import serve
from aioquic.quic.configuration import QuicConfiguration

CERT_DIR = Path(__file__).resolve().parents[1] / "certs"


async def main():
    config = QuicConfiguration(is_client=False, alpn_protocols=["comnet-chat"])
    config.load_cert_chain(CERT_DIR / "cert.pem", CERT_DIR / "key.pem")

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
        await asyncio.Event().wait()
    finally:
        server.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass