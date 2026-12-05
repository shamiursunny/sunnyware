import os
import sys
import subprocess
import shutil

TARGET_FILE = "static/chat.html"
BACKUP_FILE = "static/chat.html.tmpbak"

VOICE_JS = """
// --- VOICE INPUT LOGIC ---
(function initVoiceInput() {
    const micBtn = document.getElementById('micBtn');
    const chatInput = document.getElementById('chatInput');
    if (!micBtn || !chatInput) return;

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        micBtn.title = "Voice input not supported in this browser";
        micBtn.style.opacity = "0.5";
        return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    let isListening = false;

    micBtn.addEventListener('click', (e) => {
        e.preventDefault();
        if (isListening) {
            recognition.stop();
            return;
        }
        try {
            recognition.start();
        } catch (err) {
            console.warn('Speech recognition error:', err);
        }
    });

    recognition.onstart = () => {
        isListening = true;
        micBtn.style.color = '#ff4d4d'; // Red color while listening
        micBtn.title = "Listening...";
    };

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        chatInput.value += (chatInput.value ? ' ' : '') + transcript;
        // Trigger input event so textarea auto-resizes if it has that logic
        chatInput.dispatchEvent(new Event('input', { bubbles: true }));
        chatInput.focus();
    };

    recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        if (event.error === 'not-allowed') {
            alert('Microphone access denied. Please allow microphone permissions in your browser settings.');
        }
        micBtn.style.color = '';
        isListening = false;
    };

    recognition.onend = () => {
        isListening = false;
        micBtn.style.color = ''; // Reset color
        micBtn.title = "Voice input";
    };
})();
// --- END VOICE INPUT LOGIC ---
"""

def main():
    print("🚀 Starting Automated Voice Input Fix...")
    
    if not os.path.exists(TARGET_FILE):
        print(f"❌ Error: {TARGET_FILE} not found.")
        sys.exit(1)

    with open(TARGET_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    if "initVoiceInput" in content:
        print("✅ Voice input logic already exists. Skipping injection.")
    else:
        shutil.copy2(TARGET_FILE, BACKUP_FILE)
        print(f"📦 Created temporary backup: {BACKUP_FILE}")

        # Find the last </script> tag to inject safely before it
        last_script_close = content.rfind("</script>")
        if last_script_close == -1:
            print("❌ Error: Could not find </script> tag to inject JS.")
            os.remove(BACKUP_FILE)
            sys.exit(1)

        new_content = content[:last_script_close] + VOICE_JS + content[last_script_close:]

        with open(TARGET_FILE, 'w', encoding='utf-8') as f:
            f.write(new_content)

        os.remove(BACKUP_FILE)
        print("✨ Successfully injected Voice Input logic into chat.html")

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(["git", "commit", "-m", "feat: add native Web Speech API voice input to chat"])
    else:
        print("No changes to commit.")

    print("\n🚢 Triggering deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

if __name__ == "__main__":
    main()