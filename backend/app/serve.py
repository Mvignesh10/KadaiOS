"""Run the container API over both private IPv6 and local IPv4."""

import os
import socket

import uvicorn


def main() -> None:
    port = int(os.getenv("PORT", "8000"))
    if socket.has_dualstack_ipv6():
        listener = socket.create_server(("::", port), family=socket.AF_INET6, dualstack_ipv6=True)
    else:
        listener = socket.create_server(("0.0.0.0", port))
    with listener:
        config = uvicorn.Config("app.main:app", proxy_headers=False)
        uvicorn.Server(config).run(sockets=[listener])


if __name__ == "__main__":
    main()
