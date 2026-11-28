#!/usr/bin/env python3
"""Small, dependency-free structural validation for this Agent Skill."""
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
skill = root / 'SKILL.md'
text = skill.read_text(encoding='utf-8')
errors = []
if not text.startswith('---\n') or '\n---\n' not in text[4:]:
    errors.append('missing YAML-style frontmatter')
for f in ('name', 'description'):
    if not re.search(r'^'+f+r':\s*\S+', text, re.M):
        errors.append('missing frontmatter field: '+f)
refs = re.findall(r'\]\((references/[^)]+|templates/[^)]+)\)', text)
for ref in refs:
    if not (root/ref).is_file():
        errors.append('broken local reference: '+ref)
if len(text.splitlines()) > 500:
    errors.append('SKILL.md >500 lines; move detail to references')
name = re.search(r'^name:\s*(.*)$', text, re.M)
if name:
    value = name.group(1).strip()
    if len(value) > 64 or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', value):
        errors.append('invalid skill name (Agent Skills specification)')
    if value != root.name:
        errors.append('skill name must match its parent folder')
desc = re.search(r'^description:\s*(.*)$', text, re.M)
if desc and not (1 <= len(desc.group(1).strip()) <= 1024):
    errors.append('description length must be 1–1024 characters')
for e in errors:
    print('FAIL:', e)
print(f'SKILL.md lines={len(text.splitlines())}, checked local links={len(refs)}')
if not errors:
    print('PASS: structural metadata and referenced files available')
sys.exit(bool(errors))
