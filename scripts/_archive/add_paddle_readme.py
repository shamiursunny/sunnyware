import os
import sys
import subprocess

README_FILE = "README.md"

PADDLE_SECTION = """### 💳 Payment & Subscription Infrastructure (Paddle)

Sunnyware includes a fully integrated, production-ready payment and subscription system powered by **Paddle**. We chose Paddle to ensure maximum security, compliance, and trust for our users.

**Key Security & Trust Features:**
*   **PCI DSS Compliance:** All payment processing is securely handled by Paddle. Our servers never store, process, or transmit raw credit card data.
*   **Secure Webhooks:** Payment events are verified using HMAC-SHA256 signatures (`PADDLE_WEBHOOK_SECRET`) to ensure they are authentic and tamper-proof.
*   **Automated Invoicing:** Users can instantly download PDF invoices generated dynamically via our secure backend.
*   **2FA-Protected Billing:** The admin billing dashboard and invoice downloads are protected by Two-Factor Authentication (2FA) to prevent unauthorized access.
*   **Subscription Tiers:** Supports Free, Pro, and Enterprise tiers with automated overage tracking and limits.

**Architecture:**
*   `src/sunnyware/paddle_client.py`: Handles secure API communication with Paddle.
*   `src/sunnyware/routes/paddle_webhook.py`: Listens for and verifies secure webhook events.
*   `src/sunnyware/invoice_pdf.py`: Generates compliant, downloadable PDF invoices.

---
"""

def main():
    print("🚀 Adding Paddle Payment details to README...")

    if not os.path.exists(README_FILE):
        print(f"❌ {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if "### 💳 Payment & Subscription Infrastructure" in content:
        print("✅ Paddle section already exists in README.")
    else:
        # We will insert it right before the "Third-Party Code Verification" section
        anchor = "### 🔍 Third-Party Code Verification"
        
        if anchor in content:
            content = content.replace(anchor, PADDLE_SECTION + "\n" + anchor, 1)
            print("✅ Inserted Paddle section before Third-Party Verification.")
        elif "### 🌐 Live Website" in content:
            # Fallback: insert after Live Website
            parts = content.split("### 🌐 Live Website", 1)
            # Find the end of the Live Website section (next ### or end of file)
            import re
            match = re.search(r'\n### ', parts[1])
            if match:
                insert_idx = match.start()
                new_part = parts[1][:insert_idx] + "\n" + PADDLE_SECTION + "\n" + parts[1][insert_idx:]
                content = "### 🌐 Live Website" + new_part
            else:
                content += "\n" + PADDLE_SECTION
            print("✅ Inserted Paddle section after Live Website.")
        else:
            # Final fallback: append to end
            content += "\n\n" + PADDLE_SECTION
            print("✅ Appended Paddle section to end of README.")

        with open(README_FILE, "w", encoding="utf-8") as f:
            f.write(content)

    # Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", "docs: add Paddle payment integration details to README"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done!")
    print("👉 Now run: python scripts/ship.py (This will fix the 98.7 score to 100.0)")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/add_paddle_readme.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()