from __future__ import annotations

import subprocess
import sys

def main() -> None:
    subprocess.run(
        [
            sys.executable,
            "-m",
            "celery",
            "-A",
            "app.celery_app.celery_app",
            "beat",
            "--loglevel=info",
        ],
        check=True,
    )


if __name__ == "__main__":
    main()