#!/usr/bin/env python3
"""Process recovered chat data: strip HTML, decode entities, produce clean markdown."""

import re
import html

INPUT_FILE = "/home/blackarch/recovered_chats.txt"
OUTPUT_MD = "/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/docs/Fusion_Swarms_Automation/Recovered_Chats/God_Model_v6_Chat_Recovery.md"
OUTPUT_RAW = "/run/media/blackarch/My_System_Backup/0_Fusion_Swarms_Of_Agents/docs/Fusion_Swarms_Automation/Recovered_Chats/raw_recovered_chats.txt"

# Read first 41 lines
with open(INPUT_FILE, "r", errors="replace") as f:
    lines = []
    for i, line in enumerate(f):
        if i >= 41:
            break
        lines.append(line)

raw_text = "".join(lines)

# Save raw lines 1-41
with open(OUTPUT_RAW, "w") as f:
    f.write(raw_text)
print(f"[OK] Raw file saved to {OUTPUT_RAW}")

# --- Cleaning pipeline ---

text = raw_text

# 1. Replace <br> and <br/> with newlines
text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)

# 2. Remove all HTML tags (span, div, etc.)
text = re.sub(r'<[^>]+>', '', text)

# 3. Decode HTML entities
text = html.unescape(text)

# 4. Also handle any remaining manual entities just in case
replacements = {
    '&quot;': '"',
    '&#x27;': "'",
    '&lt;': '<',
    '&gt;': '>',
    '&amp;': '&',
    '&#39;': "'",
}
for ent, char in replacements.items():
    text = text.replace(ent, char)

# 5. Remove lines that are pure hex hashes (recovered binary artifacts)
cleaned_lines = []
for line in text.split('\n'):
    stripped = line.strip()
    # Skip lines that are only hex characters (hash/binary artifacts)
    if stripped and re.match(r'^[0-9a-fA-F]+$', stripped):
        continue
    cleaned_lines.append(line)

text = '\n'.join(cleaned_lines)

# 6. Collapse excessive blank lines (more than 2 consecutive)
text = re.sub(r'\n{4,}', '\n\n\n', text)

# 7. Strip leading/trailing whitespace
text = text.strip()

# Build markdown output
md_content = f"""# God Model v6.0: Static Oracle Theory - Recovered Chat

> **Source**: Recovered from `/home/blackarch/recovered_chats.txt` (lines 1-41)
> **Date Processed**: 2026-01-31
> **Status**: Recovered and cleaned from HTML-encoded agent conversation

---

## Recovered Content

{text}

---

*This file was automatically processed from recovered chat data. Some formatting may be imperfect due to the recovery process.*
"""

with open(OUTPUT_MD, "w") as f:
    f.write(md_content)
print(f"[OK] Markdown file saved to {OUTPUT_MD}")

# Print a preview
print("\n--- Preview (first 3000 chars of cleaned content) ---")
print(text[:3000])
