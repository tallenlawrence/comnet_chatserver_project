from aioquic.quic.configuration import QuicConfiguration

server_config = QuicConfiguration(is_client=False)
server_config.load_cert_chain("cert.pem", "key.pem")
