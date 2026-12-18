import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

# Dummy env so imports do not fail
os.environ.setdefault("NEON_DATABASE_URL", "")
os.environ.setdefault("LLM_BASE_URL", "http://localhost:9999/v1")
os.environ.setdefault("LLM_API_KEY", "test")
os.environ.setdefault("LLM_MODEL", "test-model")

import sys
from unittest.mock import MagicMock

# Mock heavy dependencies that fail to install or compile in CI environments
# but are not strictly needed to run the unit tests.
try:
    import llama_cpp
except (ImportError, RuntimeError, OSError):
    sys.modules['llama_cpp'] = MagicMock()
    sys.modules['llama_cpp.llama'] = MagicMock()
    sys.modules['llama_cpp.llama_cpp'] = MagicMock()
    sys.modules['llama_cpp.llama_chat_format'] = MagicMock()
    sys.modules['llama_cpp.llama_tokenizer'] = MagicMock()
    sys.modules['llama_cpp._internals'] = MagicMock()

# You can add other heavy libraries here if they cause issues in CI
