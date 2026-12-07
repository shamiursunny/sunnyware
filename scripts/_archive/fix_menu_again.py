import os
import sys
import subprocess

CHAT_FILE = "static/chat.html"

def main():
    print("🚀 Applying Ultimate Chat Menu Scroll Fix...")

    if not os.path.exists(CHAT_FILE):
        print(f"❌ Error: {CHAT_FILE} not found.")
        sys.exit(1)

    with open(CHAT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Remove the old broken fix if it exists
    old_css = """
    /* Fix for sidebar dropdown menu cutoff */
    .chatOptionsMenu {
        max-height: 60vh !important;
        overflow-y: auto !important;
        z-index: 9999 !important;
    }
    """
    content = content.replace(old_css, "")

    # New bulletproof CSS
    new_css = """
    /* Ultimate Fix for sidebar dropdown menu */
    .chatOptionsMenu {
        max-height: 50vh !important;
        overflow-y: auto !important;
        z-index: 9999 !important;
        /* Force it to open upwards from the 3 dots */
        bottom: 100% !important;
        top: auto !important;
        margin-bottom: 5px !important;
    }
    """

    if "Ultimate Fix for sidebar dropdown menu" not in content:
        if "</style>" in content:
            content = content.replace("</style>", new_css + "\n</style>", 1)
            with open(CHAT_FILE, 'w', encoding='utf-8') as f:
                f.write(content)
            print("✨ Successfully injected the Ultimate Scroll CSS.")
        else:
            print("❌ Could not find </style> tag.")
            sys.exit(1)
    else:
        print("✅ CSS already applied.")

    # Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", CHAT_FILE])
    subprocess.run(["git", "commit", "-m", "fix(ui): ultimate fix for chat menu opening upwards and scrolling"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check your live site in 2 minutes.")

if __name__ == "__main__":
    main()