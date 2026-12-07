import os
import sys
import subprocess

CHAT_FILE = "static/chat.html"

def main():
    print("🚀 Applying Permanent Chat Menu Fix...")

    if not os.path.exists(CHAT_FILE):
        print(f"❌ Error: {CHAT_FILE} not found.")
        sys.exit(1)

    with open(CHAT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # The exact CSS needed to force it open upwards and scroll
    new_css = """
    /* Permanent Fix for #chatOptionsMenu opening upwards */
    #chatOptionsMenu {
        bottom: 100% !important;
        top: auto !important;
        margin-bottom: 5px !important;
        max-height: 55vh !important;
        overflow-y: auto !important;
        z-index: 9999 !important;
        display: none;
    }
    #chatOptionsMenu.open {
        display: block !important;
    }
    """

    if "Permanent Fix for #chatOptionsMenu" not in content:
        if "</style>" in content:
            # Inject right before the closing </style> tag
            content = content.replace("</style>", new_css + "\n</style>", 1)
            with open(CHAT_FILE, 'w', encoding='utf-8') as f:
                f.write(content)
            print("✨ Successfully injected the permanent CSS fix.")
        else:
            print("❌ Could not find </style> tag.")
            sys.exit(1)
    else:
        print("✅ Permanent CSS fix is already applied.")

    # Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", CHAT_FILE])
    subprocess.run(["git", "commit", "-m", "fix(ui): permanent fix for chat options menu opening upwards"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check your live site in 2 minutes.")

if __name__ == "__main__":
    main()