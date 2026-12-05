import subprocess
import sys
import os

def run_cmd(cmd):
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        sys.exit(1)
    return result.stdout

def main():
    print("🚀 Starting Git History Scrub for favicon.png...")
    
    # 1. Remove the file from the entire Git history using filter-branch
    # This rewrites all commits to not contain the PNG
    print("🧹 Scrubbing history (this may take a moment)...")
    run_cmd('git filter-branch --force --index-filter "git rm --cached --ignore-unmatch static/favicon.png" --prune-empty --tag-name-filter cat -- --all')
    
    # 2. Clean up the backup refs created by filter-branch
    print("🧽 Cleaning up backup refs...")
    run_cmd('rm -rf .git/refs/original/')
    run_cmd('git reflog expire --expire=now --all')
    run_cmd('git gc --prune=now --aggressive')
    
    # 3. Force push to both GitHub and Hugging Face
    # Note: GitHub allows force pushes, Hugging Face requires it after history rewrite
    print("🚢 Force pushing clean history to GitHub (origin)...")
    run_cmd('git push origin main --force')
    
    print("🚢 Force pushing clean history to Hugging Face (hf)...")
    # Hugging Face uses 'hf' remote, we need to force push the scrubbed history
    run_cmd('git push hf main --force')
    
    # 4. Push the tag as well (if needed, force it)
    print("🏷️ Force pushing tags...")
    run_cmd('git push origin --tags --force')
    run_cmd('git push hf --tags --force')
    
    print("\n🎉 History scrubbed and pushed successfully!")

if __name__ == "__main__":
    main()