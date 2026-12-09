import socket

def get_local_ipv4():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        # Does not actually send data; just determines the outbound interface
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]

print(get_local_ipv4())