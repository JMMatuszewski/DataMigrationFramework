"""Initialize local secrets once. Never replace existing credentials."""

import secrets
from pathlib import Path

if __name__ == "__main__":
    lines = Path(".env.example").read_text(encoding="utf-8").splitlines()
    with Path(".env").open("x", encoding="utf-8") as output:
        for line in lines:
            if line.endswith("_PASSWORD="):
                line += secrets.token_hex(24)
            print(line, file=output)
