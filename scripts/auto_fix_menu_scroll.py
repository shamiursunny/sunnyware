import os
import sys
import subprocess
from html.parser import HTMLParser

HTML_FILE = "static/chat.html"
BACKUP_FILE = "static/chat.html.bak"

CSS_TO_INJECT = """
/* --- AUTO-INJECTED UI FIX: Scrollable Model Menu --- */
#modelMenu {
    max-height: calc(100vh - 120px);
    overflow-y: auto;
}
#modelMenu::-webkit-scrollbar {
    width: 6px;
}
#modelMenu::-webkit-scrollbar-track {
    background: transparent;
}
#modelMenu::-webkit-scrollbar-thumb {
    background: #555;
    border-radius: 10px;
}
#modelMenu::-webkit-scrollbar-thumb:hover {
    background: #888;
}
/* --- END AUTO-INJECTED UI FIX --- */
"""

class HTMLValidator(HTMLParser):
    """Simple HTML validator to check for unclosed tags (sanity check)."""
    def __init__(self):
        super().__init__()
        self.stack = []
        self.errors = []
        self.void_elements = {'img', 'br', 'hr', 'input', 'meta', 'link', 'area', 'base', 'col', 'embed', 'param', 'source', 'track', 'wbr'}

    def handle_starttag(self, tag, attrs):
        if tag not in self.void_elements:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.void_elements:
            return
        if not self.stack:
            self.errors.append(f"Unexpected closing tag: </{tag}>")
        elif self.stack[-1] == tag:
            self.stack.pop()
        else:
            self.errors.append(f"Mismatched closing tag: </{tag}> (expected </{self.stack[-1]}>)")

def main():
    print("Starting Automated UI Fix...")
    
    if not os.path.exists(HTML_FILE):
        print(f"Error: {HTML_FILE} not found. Are you in the project root?")
        sys.exit(1)

    # 1. Read original file
    with open(HTML_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 2. Check if already applied
    if "AUTO-INJECTED UI FIX" in content:
        print("CSS fix already exists in chat.html. Skipping injection.")
    else:
        # 3. Create backup
        print(f"Creating backup at {BACKUP_FILE}")
        with open(BACKUP_FILE, 'w', encoding='utf-8') as f:
            f.write(content)

        # 4. Inject CSS right before the first </style> tag
        if "</style>" not in content:
            print("Error: Could not find </style> tag to inject CSS.")
            sys.exit(1)
            
        new_content = content.replace("</style>", CSS_TO_INJECT + "\n</style>", 1)

        # 5. Validate HTML structure before saving
        print("Validating HTML structure...")
        validator = HTMLValidator()
        validator.feed(new_content)
        
        if validator.errors:
            print("HTML Validation Failed! Aborting to prevent breaking the app.")
            for err in validator.errors[:5]: # Show first 5 errors
                print(f"   - {err}")
            sys.exit(1)
            
        print("HTML validation passed.")

        # 6. Write updated content
        with open(HTML_FILE, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print(f"Successfully injected CSS into {HTML_FILE}")

    # 7. Run Pre-Push Checks (if the file exists)
    if os.path.exists("scripts/pre_push_check.py"):
        print("\nRunning pre-push checks...")
        check_result = subprocess.run([sys.executable, "scripts/pre_push_check.py"])
        if check_result.returncode != 0:
            print("Pre-push checks failed. Aborting deployment.")
            sys.exit(1)
    else:
        print("\nSkipping pre_push_check.py (file not found).")

    # 8. Run the Ship Script
    print("\nTriggering deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

if __name__ == "__main__":
    main()