import os
import sys
import subprocess

CONFTEST_PATH = "tests/conftest.py"

CONFTEST_CONTENT = '''import sys
from unittest.mock import MagicMock

# Mock heavy dependencies that fail to install or compile in CI environments
# but are not strictly needed to run the unit tests.
try:
    import llama_cpp
except ImportError:
    sys.modules['llama_cpp'] = MagicMock()
    sys.modules['llama_cpp.llama'] = MagicMock()
    sys.modules['llama_cpp.llama_cpp'] = MagicMock()
    sys.modules['llama_cpp.llama_chat_format'] = MagicMock()
    sys.modules['llama_cpp.llama_tokenizer'] = MagicMock()
    sys.modules['llama_cpp._internals'] = MagicMock()

# You can add other heavy libraries here if they cause issues in CI
'''

def main():
    print("🚀 Setting up CI Mocks (conftest.py)...")

    # Ensure tests directory exists
    os.makedirs("tests", exist_ok=True)

    if os.path.exists(CONFTEST_PATH):
        with open(CONFTEST_PATH, "r", encoding="utf-8") as f:
            existing = f.read()
        if "llama_cpp" in existing:
            print("✅ conftest.py already has llama_cpp mock. Skipping.")
            return
        else:
            print("⚠️ conftest.py exists but doesn't have mocks. Appending...")
            with open(CONFTEST_PATH, "a", encoding="utf-8") as f:
                f.write("\n" + CONFTEST_CONTENT)
    else:
        with open(CONFTEST_PATH, "w", encoding="utf-8") as f:
            f.write(CONFTEST_CONTENT)
        print(f"✅ Created {CONFTEST_PATH} with mock dependencies.")

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", CONFTEST_PATH])
    subprocess.run(["git", "commit", "-m", "test: mock llama_cpp in conftest.py for CI"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Go check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()