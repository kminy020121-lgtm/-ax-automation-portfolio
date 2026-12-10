"""Install the team's AI rule files into a project with one command.

Copies rules/*.md into <project>/.claude/rules/ and adds a pointer to <project>/CLAUDE.md, so the
AI agent in that project reads the rules automatically. Safe to run again: it updates the files and
never adds the pointer twice. A teammate's own notes in CLAUDE.md are left untouched.

Run:  python 07_ai_rule_files/install.py <project_dir>
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MARK = "<!-- team-rules -->"


def install(project):
    project = Path(project)
    dest = project / ".claude" / "rules"
    dest.mkdir(parents=True, exist_ok=True)
    copied = []
    for f in sorted((HERE / "rules").glob("*.md")):
        shutil.copy2(f, dest / f.name)
        copied.append(f.name)
    claude_md = project / "CLAUDE.md"
    text = claude_md.read_text(encoding="utf-8") if claude_md.exists() else ""
    if MARK not in text:
        block = f"\n{MARK}\n## Team rules\nFollow every file in `.claude/rules/` before building reports or dashboards.\n"
        claude_md.write_text(text + block, encoding="utf-8")
    return copied


if __name__ == "__main__":
    files = install(sys.argv[1] if len(sys.argv) > 1 else ".")
    print(f"[OK] installed {len(files)} rule file(s): {', '.join(files)}")
