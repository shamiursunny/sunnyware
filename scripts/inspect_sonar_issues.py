import os

# The files and their approximate flagged lines based on previous logs
targets = {
    "src/sunnyware/analytics_store.py": [340],
    "scripts/generate_test_report.py": [54],
    "src/sunnyware/golden.py": [172],
    "src/sunnyware/system_metrics.py": [107],
    "scripts/ship.py": [96, 52],
    "scripts/verify_deployed.py": [39],
    "src/sunnyware/webhooks_out.py": [266]
}

def print_context(filepath, lines, context=8):
    if not os.path.exists(filepath):
        print(f"❌ File not found: {filepath}")
        return
    
    print(f"\n{'='*70}")
    print(f"📄 FILE: {filepath}")
    print(f"{'='*70}")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        all_lines = f.readlines()
        
    for line_num in lines:
        # If the line number is out of bounds, just print the whole function or file
        if line_num > len(all_lines):
            print(f"⚠️ Line {line_num} is out of bounds (File has {len(all_lines)} lines)")
            continue
            
        start = max(0, line_num - context)
        end = min(len(all_lines), line_num + context)
        
        print(f"\n--- Lines {start+1} to {end} (Flagged line {line_num}) ---")
        for i in range(start, end):
            marker = "👉 " if i + 1 == line_num else "   "
            print(f"{marker}{i+1:4d} | {all_lines[i].rstrip()}")

if __name__ == "__main__":
    print("🔍 Extracting code context for SonarCloud issues...")
    for file, lines in targets.items():
        print_context(file, lines)
    print("\n✅ Done! Please copy and paste this entire output.")