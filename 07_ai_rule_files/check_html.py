"""Check an HTML report against the locked rules in rules/report-design.md.

The rule file tells the AI what to do; this script checks that it actually did it.
Run:  python 07_ai_rule_files/check_html.py report.html   (exit code 1 if any rule fails)
"""
import re
import sys
from pathlib import Path


def check(html):
    fails = []
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, flags=re.S)) + "\n" + \
          "\n".join(re.findall(r'style="([^"]*)"', html))
    outside_root = re.sub(r":root\s*(\[[^\]]*\])?\s*\{[^}]*\}", "", css)
    for h in sorted(set(re.findall(r"#[0-9a-fA-F]{3,8}\b", outside_root))):
        fails.append(f"hex color {h} outside :root (use a token)")
    for w in sorted(set(int(x) for x in re.findall(r"font-weight\s*:\s*(\d+)", css))):
        if w > 600:
            fails.append(f"font-weight {w} > 600")
    for r in sorted(set(int(x) for x in re.findall(r"border-radius\s*:\s*(\d+)px", css))):
        if r > 16:
            fails.append(f"border-radius {r}px > 16px")
    return fails


def main(path):
    fails = check(Path(path).read_text(encoding="utf-8"))
    for f in fails:
        print(f"[FAIL] {f}")
    print(f"[OK] {path}: all locked rules pass" if not fails else f"[FAIL] {len(fails)} rule(s) broken")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
