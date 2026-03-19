#!/usr/bin/env python3
"""
Clean up datetime/date imports in Python files.
This script:
1. Removes any 'date' or 'datetime' from typing imports
2. Consolidates all datetime/date imports into a single 'from datetime import X' line
3. Removes duplicate import lines
"""

import re
from pathlib import Path

def clean_file(filepath: Path):
    """Clean up datetime imports in a single file."""
    try:
        lines = filepath.read_text(encoding='utf-8').split('\n')
    except Exception as e:
        print(f"  Error reading {filepath}: {e}")
        return False

    changed = False
    new_lines = []
    datetime_types_needed = set()

    i = 0
    while i < len(lines):
        line = lines[i]
        original_line = line

        # Check if this is a typing import line that contains date or datetime
        if re.match(r'^from typing import', line) and ('date' in line or 'datetime' in line):
            # Extract imports
            match = re.search(r'from typing import (.+)', line)
            if match:
                imports_str = match.group(1)

                # Parse imports properly handling nested parentheses
                imports = []
                current = ""
                paren_count = 0
                for char in imports_str:
                    if char == '(':
                        paren_count += 1
                        current += char
                    elif char == ')':
                        paren_count -= 1
                        current += char
                    elif char == ',' and paren_count == 0:
                        if current.strip():
                            imports.append(current.strip())
                        current = ""
                    else:
                        current += char
                if current.strip():
                    imports.append(current.strip())

                # Separate type hints from datetime/date
                typing_imports = []
                for imp in imports:
                    # Keep TYPE_CHECKING and other type-checking constants
                    if imp in ['TYPE_CHECKING'] or imp.startswith('TYPE_CHECKING'):
                        typing_imports.append(imp)
                    # Skip date and datetime - we'll add them later
                    elif imp in ['date', 'datetime']:
                        datetime_types_needed.add(imp)
                    elif ',' in imp or imp.startswith('('):
                        # Complex import like "Dict, List, Optional" or "(something)"
                        typing_imports.append(imp)
                    else:
                        # Regular typing types
                        typing_imports.append(imp)

                # Rebuild the line
                if typing_imports:
                    new_line = f"from typing import {', '.join(typing_imports)}"
                    new_lines.append(new_line)
                    if new_line != original_line:
                        changed = True
                else:
                    # No typing imports left, skip this line
                    if original_line.strip():
                        changed = True
                continue

        # Check if this is a datetime import line
        elif re.match(r'^from datetime import', line):
            # Collect datetime types from this line
            match = re.search(r'from datetime import (.+)', line)
            if match:
                imports_str = match.group(1)
                imports = [x.strip() for x in imports_str.split(',')]
                for imp in imports:
                    if imp in ['date', 'datetime']:
                        datetime_types_needed.add(imp)
                        changed = True
            # We'll skip adding this line now - we'll add consolidated later
            continue

        new_lines.append(line)
        i += 1

    # Add consolidated datetime import if needed
    if datetime_types_needed:
        datetime_list = sorted(datetime_types_needed)
        datetime_line = f"from datetime import {', '.join(datetime_list)}"
        # Insert near the top, after any standard library imports but before typing
        insert_pos = 0
        # Find a good insertion point after uuid or other stdlib imports
        for idx, ln in enumerate(new_lines):
            if ln.startswith('import ') or (ln.startswith('from ') and not 'typing' in ln and not 'pydantic' in ln and not 'app.' in ln):
                insert_pos = idx + 1
            elif ln.startswith('from typing import'):
                insert_pos = idx + 1
                break
        new_lines.insert(insert_pos, datetime_line)
        changed = True

    if changed:
        filepath.write_text('\n'.join(new_lines), encoding='utf-8')
        return True

    return False

def main():
    backend_dir = Path('app')
    if not backend_dir.exists():
        print(f"Directory not found: {backend_dir}")
        return

    print("Cleaning up datetime imports...")

    files_to_check = list(backend_dir.rglob('*.py'))
    total_files = len(files_to_check)
    print(f"Checking {total_files} Python files...")

    modified_count = 0
    error_count = 0

    for i, filepath in enumerate(files_to_check, 1):
        try:
            if clean_file(filepath):
                modified_count += 1
                print(f"  Cleaned: {filepath.relative_to(Path.cwd())}")
        except Exception as e:
            error_count += 1
            print(f"  Error processing {filepath}: {e}")

        if i % 50 == 0:
            print(f"  ... processed {i}/{total_files}")

    print(f"\nComplete!")
    print(f"   Modified: {modified_count} files")
    print(f"   Errors: {error_count} files")
    print(f"\nNext: Rebuild Docker containers with: docker-compose build && docker-compose up -d")

if __name__ == '__main__':
    main()
