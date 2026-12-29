"""Turn Markdown reports into standalone HTML pages: python -m reviewer.html_report <report.md> ..."""

import argparse
import html
import re
import webbrowser
from pathlib import Path

from markdown_it import MarkdownIt

SEVERITIES = "Critical|High|Medium|Low"
VERDICT_STYLES = {
    "Block": "critical",
    "Changes requested": "high",
    "Approve with comments": "medium",
    "Approve": "ok",
}

STYLE = """
body { font: 15px/1.55 "Segoe UI", system-ui, sans-serif; color: #1f2328; max-width: 960px;
       margin: 0 auto; padding: 32px 24px; }
h1 { border-bottom: 3px solid #1f4e79; padding-bottom: 8px; color: #1f4e79; }
h2 { border-bottom: 1px solid #d0d7de; padding-bottom: 4px; margin-top: 32px; color: #1f4e79; }
h3 { margin-top: 28px; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { border: 1px solid #d0d7de; padding: 6px 10px; text-align: left; vertical-align: top;
         overflow-wrap: break-word; }
th { background: #f3f6f9; }
tr:nth-child(even) td { background: #fafbfc; }
code { font-family: Consolas, monospace; background: #f3f4f6; border-radius: 4px; padding: 1px 4px; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 6px; padding: 12px;
      white-space: pre-wrap; overflow-wrap: anywhere; }
pre code { background: none; padding: 0; }
blockquote { margin: 16px 0; padding: 8px 16px; background: #fff8e1; border-left: 4px solid #e3a008; }
.badge { display: inline-block; border-radius: 10px; padding: 1px 10px; font-size: 13px;
         font-weight: 600; color: #fff; white-space: nowrap; }
.critical { background: #a40e26; }
.high { background: #bc4c00; }
.medium { background: #8a6100; }
.low { background: #57606a; }
.ok { background: #1a7f37; }
@media print {
  body { max-width: none; padding: 0; font-size: 11pt; }
  h2, h3 { break-after: avoid; }
  tr, pre { break-inside: avoid; }
  * { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
}
"""

# The content security policy stops the page from running scripts or loading anything remote.
PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>{style}</style>
</head>
<body>
{body}</body>
</html>
"""


def _badge(style: str, label: str) -> str:
    return f'<span class="badge {style}">{label}</span>'


def to_html(markdown: str, title: str) -> str:
    # Reports contain model output and reviewed code, so raw HTML and images stay disabled.
    parser = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")
    body = parser.render(markdown)
    body = re.sub(rf"<td>({SEVERITIES})</td>", lambda m: f"<td>{_badge(m[1].lower(), m[1])}</td>", body)
    body = re.sub(
        rf"<h3>(D?\d+)\. ({SEVERITIES}): ", lambda m: f"<h3>{m[1]}. {_badge(m[2].lower(), m[2])} ", body
    )
    body = re.sub(
        rf"<strong>Verdict:</strong> ({'|'.join(VERDICT_STYLES)})",
        lambda m: f"<strong>Verdict:</strong> {_badge(VERDICT_STYLES[m[1]], m[1])}",
        body,
    )
    return PAGE.format(title=html.escape(title), style=STYLE, body=body)


def convert(paths: list[Path]) -> list[Path]:
    """Write an .html page next to each report, pointing links between reports at the pages."""
    converting = {path.resolve() for path in paths}
    pages = []
    for path in paths:

        def relink(match: re.Match) -> str:
            target = path.parent / match[1]
            if target.resolve() in converting or target.with_suffix(".html").exists():
                return f'href="{match[1].removesuffix(".md")}.html"'
            return match[0]

        markdown = path.read_text(encoding="utf-8")
        heading = re.search(r"^# (.+)$", markdown, re.MULTILINE)
        page = to_html(markdown, heading[1] if heading else path.stem)
        page = re.sub(r'href="(?![a-z]+:)([^"#]+\.md)"', relink, page)
        output = path.with_suffix(".html")
        output.write_text(page, encoding="utf-8")
        pages.append(output)
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m reviewer.html_report")
    parser.add_argument("reports", nargs="+", type=Path, help="Markdown report files")
    parser.add_argument("--open", action="store_true", help="open the first page in the browser")
    args = parser.parse_args()

    pages = convert(args.reports)
    for page in pages:
        print(f"Wrote {page}")
    if args.open:
        webbrowser.open(pages[0].resolve().as_uri())


if __name__ == "__main__":
    main()
