import re
from pathlib import Path

CHAT = Path("static/chat.html")
MOBILE = Path("static/mobile.html")
MAIN_PY = Path("src/sunnyware/main.py")

def show_meta(content, label):
    print(f"=== {label}: viewport meta ===")
    metas = re.findall(r'<meta[^>]*viewport[^>]*>', content, re.I)
    for m in metas: print("  " + m)
    if not metas: print("  (none)")

def show_limits(content):
    print("\n=== Mobile message limits ===")
    for pat in (r'IS_MOBILE\s*=.*', r'MOBILE_MAX_MESSAGES\s*=\s*\d+',
                r'MOBILE_MAX_CHATS_IN_MEMORY\s*=\s*\d+',
                r'DESKTOP_MAX_MESSAGES\s*=\s*\d+'):
        for m in re.findall(pat, content):
            print("  " + m.strip())

def show_vh(content):
    vh = len(re.findall(r'100vh', content))
    dvh = len(re.findall(r'100dvh', content))
    print(f"\n=== Viewport height usage ===\n  100vh={vh}  100dvh={dvh}")

def show_media(content):
    print("\n=== @media rules present ===")
    for m in re.findall(r'@media[^{]+', content):
        print("  " + m.strip())

def show_input_font(content):
    print("\n=== Input / textarea font-size ===")
    for m in re.findall(r'(?:textarea|input)[^{]{0,80}\{[^}]*?font-size\s*:\s*[^;\}]+', content):
        print("  " + m.replace("\n", " ")[:110])

def show_sidebar_mobile(content):
    print("\n=== Sidebar toggle markers ===")
    for pat in ("hamburger", "menu-toggle", "sidebar-toggle", "menuBtn",
                "toggleSidebar", "sidebar-open"):
        if pat in content:
            print(f"  found: {pat}")

def main():
    if CHAT.exists():
        c = CHAT.read_text(encoding="utf-8")
        show_meta(c, "chat.html")
        show_limits(c)
        show_vh(c)
        show_media(c)
        show_input_font(c)
        show_sidebar_mobile(c)
    else:
        print("chat.html missing")

    print("\n\n=== mobile.html (first 40 lines) ===")
    if MOBILE.exists():
        m = MOBILE.read_text(encoding="utf-8")
        for line in m.splitlines()[:40]:
            print("  " + line)
        if len(m.splitlines()) > 40:
            print(f"  … ({len(m.splitlines()) - 40} more lines)")
        print("\n  contains 'API Key' prompt:",
              "yes" if "API Key" in m or "prompt(" in m else "no")
        print("  contains /auth/google:",
              "yes" if "/auth/google" in m else "no")
    else:
        print("  mobile.html missing")

    print("\n\n=== backend OAuth routes ===")
    if MAIN_PY.exists():
        p = MAIN_PY.read_text(encoding="utf-8")
        for route in ("/auth/google", "/auth/callback", "/auth/status", "/login"):
            print(f"  {route}: {'yes' if route in p else 'no'}")
    else:
        print("main.py missing")

    print("\n=== any UA-based redirect to mobile.html? ===")
    if MAIN_PY.exists():
        p = MAIN_PY.read_text(encoding="utf-8")
        hit = any(x in p for x in ("mobile.html", "Mobile/", "is_mobile"))
        print("  possible UA redirect in main.py:", hit)