# QUIC Chat

**ECE:3540 · Communication Networks · Final Project**

Tallen Lawrence and Kaden Leliefeld

This desktop app sends group and private messages over QUIC on **UDP port 4433**. Run one server and multiple clients on a single computer or across a local network.

## Install on each computer

The examples use Python 3.12 with Tkinter. If your system uses `python3`, use it in place of `python` throughout this guide. [Download and extract the ZIP](https://github.com/tallenlawrence/comnet_chatserver_project/archive/refs/heads/main.zip) or clone the repository.

```sh
git clone https://github.com/tallenlawrence/comnet_chatserver_project.git
cd comnet_chatserver_project
```

Run the remaining commands from the project folder containing `src`.

> Optionally, create and activate a Python virtual environment before installing dependencies to avoid conflicts with existing packages.

Install the dependencies with one command.

```sh
python -m pip install aioquic cryptography PyNaCl
```

## Set up certificates

**Joining a server?** The bundled `src/client/ca.pem` lets clients verify the team's server. For another host, back up that file and replace it with the host's public certificate authority (CA) certificate. Then [connect a client](#connect-a-client).

**Already have a configured host?** If `src/certs/cert.pem` and `src/certs/key.pem` are in place and the certificate covers the current IP address, [start the server](#start-the-server).

### First-time host setup

The team's private signing key stays off GitHub. To create your own CA, use a fresh copy of the project on the host.

1. Rename `src/client/ca.pem` to `ca.team.pem` in the same folder. The setup script refuses to overwrite an existing CA.
2. Run `python src/scripts/cert_gen.py init-ca` once. Choose a password and save it for future certificate renewals.
3. Choose **one** command below and enter the CA password when prompted.

| Where clients will connect | Command |
| --- | --- |
| Test on one computer | `python src/scripts/cert_gen.py issue 127.0.0.1` |
| Local network, automatically detected IPv4 address | `python src/scripts/cert_gen.py issue` |
| Specific LAN address (replace the example IP) | `python src/scripts/cert_gen.py issue 192.168.1.25` |

For a single-computer test, the client is ready. For a LAN test, share only the new `src/client/ca.pem` with the other computers through a trusted channel. Keep `src/certs/ca-key.pem` and `src/certs/key.pem` private. Leave demo certificates and keys out of Git.

## Start the server

```sh
python src/server/server_gui.py
```

Click **Start**. The server listens on all IPv4 interfaces. For a LAN test, give clients the host's LAN address shown under `Certificate IP addresses` in the log. Click **Stop** to shut down the server.

## Connect a client

```sh
python src/client/client_gui.py
```

1. Choose a unique username without spaces.
2. Enter `127.0.0.1` on the server computer or the server's LAN IPv4 address on another computer. Leave off the port number.
3. Click **Connect** and look for your username in the `Online` list.

### Test with two clients

Run the client command in two separate terminals. Connect as `Alex` and `Sam`, then send these messages from Alex's window.

| Input | Expected result |
| --- | --- |
| `Hello everyone` | Both clients and the server log display the message. |
| `/dm Sam Can you see this?` | Alex sees a sent copy and Sam receives a private message. The server log omits the message body. |
| `/help` | Alex sees the available commands. |

Type in the server window and press **Send** to announce a message to all connected clients. Click **Disconnect** in a client to leave. The chat stays visible until you close the window. The server does not replay messages from before you joined or while you were offline.

## How messages travel

Each client verifies the server certificate during the QUIC handshake. TLS 1.3 protects the connection, and a bidirectional QUIC stream carries newline-delimited JSON messages. The server reads and broadcasts public messages. For direct messages, PyNaCl encrypts the body on the sender's computer before the server forwards it. Clients rely on the server to associate usernames with public keys.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| `CA files already exist` | For a fresh demo, check the rename step. On a configured host, reuse the existing CA and run `issue` if needed. |
| Certificate verification fails after changing networks | On the CA host, rerun the certificate issuance command with the new LAN address and restart the server. Clients can keep the same CA certificate. |
| Local connections work but LAN connections time out | Check that both devices can reach each other and the host firewall allows inbound UDP 4433 on the local network. |
| `Name already taken` | Reopen the client and choose another username. |
