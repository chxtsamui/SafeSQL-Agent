from __future__ import annotations

import shutil
import subprocess
import threading
import time
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
BACKEND_VENV_PYTHON = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
FRONTEND_ENV = FRONTEND_DIR / ".env"
FRONTEND_ENV_EXAMPLE = FRONTEND_DIR / ".env.example"


class ManagedProcess:
    def __init__(self, name: str, command: list[str], workdir: Path) -> None:
        self.name = name
        self.command = command
        self.workdir = workdir
        self.process: subprocess.Popen[str] | None = None
        self.thread: threading.Thread | None = None

    def start(self) -> None:
        self.process = subprocess.Popen(
            self.command,
            cwd=str(self.workdir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self.thread = threading.Thread(target=self._stream_output, daemon=True)
        self.thread.start()

    def _stream_output(self) -> None:
        if not self.process or not self.process.stdout:
            return
        for line in self.process.stdout:
            text = line.rstrip()
            if text:
                print(f"[{self.name}] {text}")

    def poll(self) -> int | None:
        if not self.process:
            return None
        return self.process.poll()

    def stop(self) -> None:
        if not self.process or self.process.poll() is not None:
            return

        try:
            self.process.terminate()
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        except OSError:
            pass


def ensure_frontend_env() -> None:
    if not FRONTEND_ENV.exists() and FRONTEND_ENV_EXAMPLE.exists():
        shutil.copyfile(FRONTEND_ENV_EXAMPLE, FRONTEND_ENV)
        print("[bootstrap] frontend/.env was created from .env.example")


def build_processes() -> list[ManagedProcess]:
    if not BACKEND_VENV_PYTHON.exists():
        raise FileNotFoundError(
            f"Backend virtualenv python was not found: {BACKEND_VENV_PYTHON}"
        )

    return [
        ManagedProcess(
            name="database-mcp",
            command=[str(BACKEND_VENV_PYTHON), "mcp_servers/database_server.py"],
            workdir=BACKEND_DIR,
        ),
        ManagedProcess(
            name="audit-skill-mcp",
            command=[str(BACKEND_VENV_PYTHON), "mcp_servers/audit_skill_server.py"],
            workdir=BACKEND_DIR,
        ),
        ManagedProcess(
            name="backend",
            command=[
                str(BACKEND_VENV_PYTHON),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
                "--reload",
            ],
            workdir=BACKEND_DIR,
        ),
        ManagedProcess(
            name="frontend",
            command=["cmd", "/c", "npm", "run", "dev"],
            workdir=FRONTEND_DIR,
        ),
    ]


def main() -> int:
    ensure_frontend_env()
    processes = build_processes()

    print("SafeSQL-Agent dev stack is starting...")
    print(f"workspace: {ROOT_DIR}")
    print("services:")
    print("  - backend: http://127.0.0.1:8000")
    print("  - frontend: http://localhost:5173")
    print("  - database mcp: http://127.0.0.1:8101")
    print("  - audit skill mcp: http://127.0.0.1:8102")
    print("Press Ctrl+C once to stop all services.\n")

    for managed in processes:
        managed.start()
        time.sleep(0.8)

    exit_code = 0
    try:
        while True:
            for managed in processes:
                code = managed.poll()
                if code is not None and code != 0:
                    print(f"\n[supervisor] {managed.name} exited with code {code}. Stopping the stack.")
                    exit_code = code
                    raise KeyboardInterrupt
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[supervisor] stopping services...")
    finally:
        for managed in reversed(processes):
            managed.stop()
        time.sleep(1)
        print("[supervisor] all services stopped.")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
