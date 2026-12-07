import os
import sys
import re
import subprocess

CHAT_FILE = "static/chat.html"

def main():
    print("🚀 Starting Chat Menu Scroll Fix...")

    if not os.path.exists(CHAT_FILE):
        print(f"❌ Error: {CHAT_FILE} not found.")
        sys.exit(1)

    with open(CHAT_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Find the class or ID of the menu containing "Select messages"
    # We search for a div or ul that contains "Select messages"
    match = re.search(r'<(div|ul)[^>]*(?:id|class)="([^"]+)"[^>]*>[^<]*<[^>]*>\s*(?:<[^>]*>)*\s*Select messages', content)
    
    if not match:
        # Fallback: try to find just the word "Select messages" and grab the closest parent class
        match = re.search(r'<(div|ul)[^>]*class="([^"]+)"[^>]*>[\s\S]*?Select messages', content)

    if not match:
        print("❌ Could not automatically find the menu container class. Please check the HTML manually.")
        sys.exit(1)

    menu_class = match.group(2)
    # If it has multiple classes, just use the first one to be safe
    if " " in menu_class:
        menu_class = menu_class.split(" ")[0]
    
    print(f"🎯 Found menu container class: .{menu_class}")

    # 2. Inject the CSS rule safely into the <style> block
    css_rule = f"""
    /* Fix for sidebar dropdown menu cutoff */
    .{menu_class} {{
        max-height: 60vh !important;
        overflow-y: auto !important;
        z-index: 9999 !important;
    }}
    """

    if f".{menu_class} {{" in content and "max-height: 60vh !important;" in content:
        print("✅ CSS fix is already applied. Skipping injection.")
    else:
        # Inject right before the closing </style> tag
        if "</style>" in content:
            content = content.replace("</style>", css_rule + "\n</style>", 1)
            with open(CHAT_FILE, 'w', encoding='utf-8') as f:
                f.write(content)
            print("✨ Successfully injected scrollable CSS for the menu.")
        else:
            print("❌ Could not find </style> tag to inject CSS.")
            sys.exit(1)

    # 3. Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", CHAT_FILE])
    subprocess.run(["git", "commit", "-m", "fix(ui): make sidebar dropdown menu scrollable to prevent cutoff"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check your live site in 2 minutes.")

if __name__ == "__main__":
    main()