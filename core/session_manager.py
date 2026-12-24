import subprocess
import time
import urllib.request
import urllib.error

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

    def __init__(self):
        self.process = None
        self.log_file = None

        self.active_model = None
        self.active_mode = None

    @property
    def base_url(self):
        return f"http://{SERVER_HOST}:{SERVER_PORT}"

    def _server_ready(self):
        try:
            request = urllib.request.Request(
                f"{self.base_url}/health"
            )

            with urllib.request.urlopen(
                request,
                timeout=2
            ) as response:
                return response.status == 200

        except Exception:
            return False

    def start(
        self,
        model_path: str,
        mode: str,
        context_size: int = DEFAULT_CONTEXT_SIZE,
    ):

        if mode not in ("fast", "deep"):
            raise ValueError(
                "Mode must be 'fast' or 'deep'."
            )

        if self.process and self.process.poll() is None:
            raise RuntimeError(
                "AURORA server is already running."
            )

        model_path = Path(model_path)

        if not LLAMA_SERVER_PATH.is_file():
            raise FileNotFoundError(
                f"llama-server.exe not found: {LLAMA_SERVER_PATH}"
            )

        if not model_path.is_file():
            raise FileNotFoundError(
                f"Model not found: {model_path}"
            )

        if self._server_ready():
            raise RuntimeError(
                "Port 8080 already has a running server. "
                "Stop the existing server before starting AURORA."
            )

        reasoning = "off" if mode == "fast" else "on"

        command = [
            str(LLAMA_SERVER_PATH),
            "-m", str(model_path),
            "-dev", "CUDA0",
            "-c", str(context_size),
            "-ngl", str(GPU_LAYERS),
            "--reasoning", reasoning,
            "--host", SERVER_HOST,
            "--port", str(SERVER_PORT),
        ]

        SERVER_LOG_PATH.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.log_file = open(
            SERVER_LOG_PATH,
            "a",
            encoding="utf-8"
        )

        try:
            self.process = subprocess.Popen(
                command,
                cwd=str(LLAMA_SERVER_PATH.parent),
                stdout=self.log_file,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=(
                    subprocess.CREATE_NO_WINDOW
                    if hasattr(subprocess, "CREATE_NO_WINDOW")
                    else 0
                ),
            )

            start_time = time.monotonic()

            while (
                time.monotonic() - start_time
                < SERVER_STARTUP_TIMEOUT
            ):

                if self.process.poll() is not None:
                    raise RuntimeError(
                        "llama-server exited unexpectedly. "
                        f"Check log: {SERVER_LOG_PATH}"
                    )

                if self._server_ready():
                    self.active_model = str(model_path)
                    self.active_mode = mode
                    return

                time.sleep(1)

            raise TimeoutError(
                "llama-server startup timed out. "
                f"Check log: {SERVER_LOG_PATH}"
            )

        except Exception:
            self.stop()
            raise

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
