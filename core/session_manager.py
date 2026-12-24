import subprocess
import time
import urllib.request
from pathlib import Path

from config.settings import (
    LLAMA_SERVER_PATH,
    SERVER_HOST,
    SERVER_PORT,
    DEFAULT_CONTEXT_SIZE,
    GPU_LAYERS,
    SERVER_STARTUP_TIMEOUT,
    SERVER_LOG_PATH,
)


class SessionManager:
    """Owns the llama-server process started by this AURORA instance."""

    def __init__(self):
        self.process = None
        self.log_file = None
        self.active_model = None
        self.active_mode = None
        self.context_size = DEFAULT_CONTEXT_SIZE

    @property
    def base_url(self):
        return f"http://{SERVER_HOST}:{SERVER_PORT}"

    def _server_ready(self):
        try:
            request = urllib.request.Request(f"{self.base_url}/health")
            with urllib.request.urlopen(request, timeout=2) as response:
                return response.status == 200
        except Exception:
            return False

    def start(self, model_path, mode, context_size=DEFAULT_CONTEXT_SIZE):
        if mode not in ("fast", "deep"):
            raise ValueError("Mode must be 'fast' or 'deep'.")
        if self.process is not None and self.process.poll() is None:
            raise RuntimeError("AURORA server is already running.")

        model_path = Path(model_path).expanduser().resolve()
        server_path = Path(LLAMA_SERVER_PATH).expanduser().resolve()

        if not server_path.is_file():
            raise FileNotFoundError(
                f"llama-server.exe not found: {server_path}. "
                "Set LLAMA_SERVER_PATH in the .env file."
            )
        if not model_path.is_file():
            raise FileNotFoundError(
                f"Model not found: {model_path}. "
                "Check the model path in config/settings.py."
            )
        if self._server_ready():
            raise RuntimeError(
                f"Port {SERVER_PORT} already has a server. "
                "Stop that server before starting AURORA."
            )

        command = [
            str(server_path),
            "-m", str(model_path),
            "-dev", "CUDA0",
            "-c", str(context_size),
            "-ngl", str(GPU_LAYERS),
            "--reasoning", "off" if mode == "fast" else "on",
            "--host", SERVER_HOST,
            "--port", str(SERVER_PORT),
        ]

        SERVER_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.log_file = open(SERVER_LOG_PATH, "a", encoding="utf-8")

        try:
            creationflags = (
                subprocess.CREATE_NO_WINDOW
                if hasattr(subprocess, "CREATE_NO_WINDOW") else 0
            )
            self.process = subprocess.Popen(
                command,
                cwd=str(server_path.parent),
                stdout=self.log_file,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=creationflags,
            )

            deadline = time.monotonic() + SERVER_STARTUP_TIMEOUT
            while time.monotonic() < deadline:
                if self.process.poll() is not None:
                    raise RuntimeError(
                        "llama-server exited unexpectedly. "
                        f"Inspect {SERVER_LOG_PATH}."
                    )
                if self._server_ready():
                    self.active_model = str(model_path)
                    self.active_mode = mode
                    self.context_size = context_size
                    return
                time.sleep(1)

            raise TimeoutError(
                "llama-server startup timed out. "
                f"Inspect {SERVER_LOG_PATH}."
            )
        except Exception:
            self.stop()
            raise

    def switch_mode(self, mode):
        """Restart only the server process; conversation data stays in memory."""
        if mode not in ("fast", "deep"):
            raise ValueError("Mode must be 'fast' or 'deep'.")
        if self.active_model is None or self.process is None:
            raise RuntimeError("No active AURORA session.")
        if mode == self.active_mode:
            return

        model_path = self.active_model
        context_size = self.context_size
        previous_mode = self.active_mode
        self.stop()
        try:
            self.start(model_path, mode, context_size)
        except Exception as switch_error:
            # Best-effort rollback so a failed mode switch does not strand the UI.
            try:
                self.start(model_path, previous_mode, context_size)
            except Exception as rollback_error:
                raise RuntimeError(
                    f"Mode switch failed ({switch_error}); restoring "
                    f"{previous_mode} also failed ({rollback_error})."
                ) from switch_error
            raise RuntimeError(
                f"Could not switch to {mode}; restored {previous_mode}. "
                f"Details: {switch_error}"
            ) from switch_error

    def stop(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self.process = None

        if self.log_file is not None:
            self.log_file.close()
            self.log_file = None

        self.active_model = None
        self.active_mode = None
