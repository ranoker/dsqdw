import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# ==========================================
# LOCAL MODEL CONFIGURATION
# ==========================================

LLAMA_SERVER_PATH = Path(
    os.getenv(
        "LLAMA_SERVER_PATH",
        str(BASE_DIR / "llama" / "llama-server.exe")
    )
)

LOCAL_MODELS = {
    "Qwen3.5-9B Q4_K_M": {
        "path": BASE_DIR / "models" / "Qwen3.5-9B-Q4_K_M.gguf",
        "api_name": "local",
    }
}

DEFAULT_LOCAL_MODEL = "Qwen3.5-9B Q4_K_M"

# ==========================================
# SERVER CONFIGURATION
# ==========================================

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8080

DEFAULT_CONTEXT_SIZE = 12288
GPU_LAYERS = 99

SERVER_STARTUP_TIMEOUT = 120

SERVER_LOG_PATH = BASE_DIR / "data" / "llama-server.log"

# ==========================================
# CLOUD CONFIGURATION (OPTIONAL)
# ==========================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-helium")
