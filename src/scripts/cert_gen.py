import argparse
import ipaddress
import socket

from datetime import datetime, timedelta, timezone
from getpass import getpass
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID


# Locate src/ regardless of where the script is launched.
SRC = Path(__file__).resolve().parents[1]
CERTS = SRC / "certs"
PEM = serialization.Encoding.PEM

# Bundle the public CA certificate with the client.
CA_CERT = SRC / "client" / "ca.pem"

# Keep private keys and the server certificate in the Git-ignored directory.
CA_KEY = CERTS / "ca-key.pem"
SERVER_KEY = CERTS / "key.pem"
SERVER_CERT = CERTS / "cert.pem"

# 1. Generate private key
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

# 2. Set subject and issuer (identical for self-signed)
subject = issuer = x509.Name([
    x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
])

# 3. Get host IPv4 address

import socket


with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Does not actually send data; just determines the outbound interface
        s.connect(("8.8.8.8", 80))
        host = s.getsockname()[0]



# 4. Build certificate with Subject Alternative Name (SAN)
now = datetime.datetime.now(datetime.timezone.utc)
cert = (
    x509.CertificateBuilder()
    .subject_name(subject)
    .issuer_name(issuer)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now)
    .not_valid_after(now + datetime.timedelta(days=365))
    .add_extension(
        x509.SubjectAlternativeName([
            x509.DNSName("localhost"),
            x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
            x509.IPAddress(ipaddress.IPv4Address(host)),
        ]),
        critical=False,
def get_local_ipv4():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return ipaddress.IPv4Address(s.getsockname()[0])
    except OSError as exc:
        raise SystemExit(
            f"IP detection failed ({exc}). Use issue <server_ip>."
        )

def new_key():
    """Generate a 2048-bit RSA private key."""
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def save_new_key(path, key, protection):
    """Save a private key without overwriting an existing one."""
    data = key.private_bytes(
        encoding=PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=protection,
    )
    path.touch(mode=0o600, exist_ok=False)
    path.write_bytes(data)


def certificate_builder(name, key, days):
    """Set the fields common to CA and server certificates."""
    now = datetime.now(timezone.utc)

    # Start five minutes early to allow for small clock differences.
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
            critical=False,
        )
    )


def init_ca():
    """Create the project CA and its password-protected signing key."""
    # Protect the CA that existing clients already trust.
    if CA_KEY.exists() or CA_CERT.exists():
        raise SystemExit("CA files already exist. Refusing to replace them.")

    # Choose a password to encrypt the CA key on disk.
    password = getpass("Choose a CA password: ")
    if not password or password != getpass("Confirm password: "):
        raise SystemExit("Passwords must be nonempty and match.")

    # Create the CA's key and identity.
    key = new_key()
    name = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "ComNet Project CA"),
    ])

    # Allow the CA to sign certificates and revocation lists.
    usage = x509.KeyUsage(
        digital_signature=False,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=True,
        crl_sign=True,
        encipher_only=None,
        decipher_only=None,
    )

    # Self-sign the root certificate. A path length of zero excludes sub-CAs.
    cert = (
        certificate_builder(name, key, days=3650)
        .issuer_name(name)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(usage, critical=True)
        .sign(key, hashes.SHA256())
    )

    # Save the encrypted signing key and the public certificate separately.
    protection = serialization.BestAvailableEncryption(password.encode())
    save_new_key(CA_KEY, key, protection)
    with CA_CERT.open("xb") as file:
        file.write(cert.public_bytes(PEM))

    print(f"Created project CA. Bundle {CA_CERT} with the client.")


def issue(server_ip):
    """Sign a server certificate for the supplied IPv4 address."""
    # Only the CA operator has the private key needed to sign.
    if not CA_KEY.exists() or not CA_CERT.exists():
        raise SystemExit("Issuing requires both ca-key.pem and ca.pem on this machine.")

    # Load the CA certificate and unlock its signing key.
    ca = x509.load_pem_x509_certificate(CA_CERT.read_bytes())
    ca_key = serialization.load_pem_private_key(
        CA_KEY.read_bytes(),
        password=getpass("CA password: ").encode(),
    )

    # Confirm the signing key belongs to the CA bundled with the client.
    if ca_key.public_key().public_numbers() != ca.public_key().public_numbers():
        raise SystemExit("The signing key does not match the bundled CA certificate.")

    # Reuse the server key on renewal, or create it on first use.
    if SERVER_KEY.exists():
        key = serialization.load_pem_private_key(
            SERVER_KEY.read_bytes(),
            password=None,
        )
    else:
        key = new_key()
        save_new_key(SERVER_KEY, key, serialization.NoEncryption())

    # List the names and addresses clients can verify.
    name = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, "ComNet Chat Server"),
    ])
    loopback = ipaddress.IPv4Address("127.0.0.1")
    names = [x509.DNSName("localhost"), x509.IPAddress(loopback)]
    if server_ip != loopback:
        names.append(x509.IPAddress(server_ip))

    # Put the server's public key in the certificate and name the CA as issuer.
    builder = (
        certificate_builder(name, key, days=365)
        .issuer_name(ca.subject)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.SubjectAlternativeName(names), critical=False)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]),
            critical=False,
        )
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(ca.public_key()),
            critical=False,
        )
    )

    # Sign with the CA's private key and replace the server certificate.
    cert = builder.sign(ca_key, hashes.SHA256())
    SERVER_CERT.write_bytes(cert.public_bytes(PEM))
    print(f"Issued certificate for {server_ip}. Restart the server to load it.")


if __name__ == "__main__":
    # Require an explicit command and validate the IP before issuing.
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-ca")
    commands.add_parser("issue").add_argument("server_ip", nargs="?", type=ipaddress.IPv4Address)
    args = parser.parse_args()

    # Create the output directory and run the selected command.
    CERTS.mkdir(exist_ok=True)
    if args.command == "init-ca":
        init_ca()
    else:
        issue(args.server_ip or get_local_ipv4())