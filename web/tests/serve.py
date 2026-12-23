"""Own an ephemeral loopback socket for Edge tests; do not adopt an existing checker."""

import socket
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from validator.api import HOST, local_server  # noqa: E402

if __name__ == "__main__":
    server = local_server()
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind((HOST, 0))
        print(f"QUEST_URL http://{HOST}:{sock.getsockname()[1]}", flush=True)

        def finish():
            sys.stdin.buffer.read()
            server.should_exit = True

        threading.Thread(target=finish, daemon=True).start()
        server.run(sockets=[sock])
