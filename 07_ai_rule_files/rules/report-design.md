# Report design rules (example)

An AI coding agent reads this file before it builds any HTML report or dashboard, so that every
teammate's output looks the same without anyone re-explaining the design. The values below are a
generic example, not a company design system.

## Locked rules — never change
1. Page background is white; grouped areas use `var(--surface-soft)` only.
2. Colors come from tokens. A hex color may appear **only inside the `:root` block**.
3. Font weight is at most `600`.
4. Corner radius is at most `16px`.
5. Charts use the chart palette (`--chart-1` … `--chart-4`), never the call-to-action color.

## Tokens
```css
:root {
  --ink: #1f2937; --muted: #6b7280; --hairline: #e5e7eb;
  --canvas: #ffffff; --surface-soft: #f9fafb;
  --cta: #4f46e5;
  --chart-1: #818cf8; --chart-2: #34d399; --chart-3: #fb7185; --chart-4: #f5ad75;
  --r-md: 8px; --r-lg: 12px; --r-xl: 16px;
}
```

## Numbers
- Change % is always `(this period ÷ comparison period) − 1`.
- Share changes are shown in %p, with the unit in the column name.

## Before you finish
Run `python 07_ai_rule_files/check_html.py <file.html>` and fix every `[FAIL]`.
