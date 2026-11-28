#!/usr/bin/env python3
"""Check optional vendored Skill entrypoints without running any third-party code."""
from pathlib import Path
import argparse
import json
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 ai-infra-visual 的五个本地第三方绘图 Skill")
    parser.add_argument("--json", action="store_true", help="JSON 格式输出")
    parser.add_argument("--strict", action="store_true", help="缺少任意后端则返回非零退出码")
    args = parser.parse_args()

    skill_root = Path(__file__).resolve().parents[1]
    vendor_root = skill_root / "third_party" / "skills"
    registry = json.loads((vendor_root / "registry.json").read_text(encoding="utf-8"))
    output = []
    for item in registry["skills"]:
        repo = vendor_root / item["directory"]
        entry = repo / item["skill_entry"]
        output.append({
            "id": item["id"],
            "available": entry.is_file(),
            "skill_entry": str(entry),
            "repo_exists": repo.is_dir(),
            "repository": item["repository"],
        })
    if args.json:
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        for item in output:
            status = "FOUND" if item["available"] else "MISSING"
            print(f"[{status:7}] {item['id']:<24} {item['skill_entry']}")
        print(f"Found {sum(item['available'] for item in output)}/{len(output)} optional skills")
    return 1 if args.strict and not all(item["available"] for item in output) else 0


if __name__ == "__main__":
    sys.exit(main())
