from aioquic.quic.configuration import QuicConfiguration


client_config = QuicConfiguration(is_client=True)
client_config.load_verify_locations("cert.pem")
