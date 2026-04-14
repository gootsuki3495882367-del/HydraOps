import os
import re
import difflib

def apply_unified_diff(diff_text: str, root_dir: str = "."):
    """
    Advanced Patching System 5.0 (High Precision):
    Supports: 
    1. Full-file override from code blocks
    2. Smart multi-hunk unified diff patching
    3. Fuzzy file path resolution
    """
    # 1. Extract Target File Path
    target_file = _identify_target_file(diff_text)
    if not target_file:
        return False, "Could not identify target file from input."
    
    full_path = os.path.join(root_dir, target_file)
    content_before = ""
    if os.path.exists(full_path):
        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
            content_before = f.read()

    # 2. Strategy A: Full Content Replacement (Preferred for small patches/small models)
    # Match large python code blocks that aren't obviously diffs
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)\n```", diff_text, re.DOTALL)
    for block in blocks:
        # Heuristic: If block is large and target file matches, it's likely a full replacement
        if len(block) > 20 and "---" not in block[:50]:
            try:
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(block)
                return True, f"Full-file synchronization applied to {target_file}"
            except Exception as e:
                return False, f"File write error: {e}"

    # 3. Strategy B: Robust Unified Diff Parsing
    success, result = _apply_patch_logic(content_before, diff_text)
    if success:
        try:
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(result)
            return True, f"Incremental patch (Unified Diff) successfully applied to {target_file}"
        except Exception as e:
            return False, f"File write error: {e}"

    return False, f"Patch failed: {result}"

def _identify_target_file(text: str) -> str:
    # Pattern 1: Standard diff headers
    patterns = [
        r"\+\+\+ b/(.*)",
        r"--- .*\n\+\+\+ (.*)",
        r"Target File: (.*)",
        r"File: (.*)"
    ]
    for p in patterns:
        match = re.search(p, text)
        if match:
            return match.group(1).strip().replace("b/", "")
    
    # Pattern 2: Regex for any .py file mentioned
    found = re.findall(r"([a-zA-Z0-9_\-/\\]+\.py)", text)
    if found:
        return found[0]
    return ""

def _apply_patch_logic(original_text: str, patch_text: str) -> tuple[bool, str]:
    """Robust hunk-by-hunk patch applier."""
    lines = original_text.splitlines(keepends=True)
    patch_lines = patch_text.splitlines(keepends=True)
    
    # 1. Split into hunks
    hunks = []
    current_hunk = []
    for line in patch_lines:
        if line.startswith('@@'):
            if current_hunk:
                hunks.append(current_hunk)
            current_hunk = [line]
        elif current_hunk:
            current_hunk.append(line)
    if current_hunk:
        hunks.append(current_hunk)
        
    if not hunks:
        return False, "No valid unified diff hunks found."
        
    # 2. Apply hunks in reverse to maintain line number validity
    # Actually, applying one by one and finding context is better
    result_lines = list(lines)
    
    for hunk in hunks:
        # Parse hunk header: @@ -start,len +start,len @@
        match = re.match(r"^@@ -(\d+),?(\d*) \+(\d+),?(\d*) @@", hunk[0])
        if not match: continue
        
        orig_start = int(match.group(1))
        # orig_len = int(match.group(2)) if match.group(2) else 1
        
        # Extract hunk content
        hunk_lines = hunk[1:]
        
        # Separate expected old lines (context and deletions)
        old_lines = []
        new_lines = []
        for hl in hunk_lines:
            if hl.startswith(' '):
                old_lines.append(hl[1:])
                new_lines.append(hl[1:])
            elif hl.startswith('-'):
                old_lines.append(hl[1:])
            elif hl.startswith('+'):
                new_lines.append(hl[1:])
        
        # Find hunk location in current file content
        # We start looking at the suggested line (orig_start - 1)
        found = False
        # Adjustment window: how far we look from the suggested line
        for offset in range(0, 500): # Check +/- 500 lines for fuzziness
            for direction in [1, -1]:
                check_idx = (orig_start - 1) + (offset * direction)
                if check_idx < 0 or check_idx + len(old_lines) > len(result_lines):
                    continue
                
                # Check if lines match
                match_fail = False
                for i in range(len(old_lines)):
                    if result_lines[check_idx + i] != old_lines[i]:
                        match_fail = True
                        break
                
                if not match_fail:
                    # Found it! Replace!
                    result_lines[check_idx : check_idx + len(old_lines)] = new_lines
                    found = True
                    break
            if found: break
            
        if not found:
            # Fallback for very small patches: just try to find the old_lines contiguous block anywhere
            old_block = "".join(old_lines).strip()
            new_block = "".join(new_lines).strip()
            total_content = "".join(result_lines)
            if old_block and old_block in total_content:
                total_content = total_content.replace(old_block, new_block, 1)
                result_lines = total_content.splitlines(keepends=True)
            else:
                return False, f"Hunk at -{orig_start} could not be matched with context."
                
    return True, "".join(result_lines)
