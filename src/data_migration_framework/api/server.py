"""Allow the launcher to drain active API requests by closing its pipe."""

import sys
from threading import Thread

import uvicorn

from data_migration_framework.core.settings import Settings

from .main import configured


def serve() -> None:
    server = uvicorn.Server(
        uvicorn.Config(configured(), host="127.0.0.1", port=Settings().api_port, access_log=False)
    )

    def watch() -> None:
        sys.stdin.buffer.read()
        server.should_exit = True

    Thread(target=watch, daemon=True).start()
    server.run()


if __name__ == "__main__":
    serve()
