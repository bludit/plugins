#!/usr/bin/env python3
"""Turn a report from analyze.py into the Markdown posted on the pull request.

The report is data produced while looking at code from a pull request, so
everything that comes out of it is escaped before it reaches the comment.
"""

import json
import sys

MARKER = "<!-- bludit-plugin-analyzer -->"

TITLES = {
    "error": "Errors — these block the merge",
    "warning": "Warnings — a maintainer will review these",
    "info": "Suggestions",
}


def escape(text):
    """Neutralize anything in a finding that could break out of the comment.

    A comment is never allowed to close the marker or open raw HTML, so < and >
    become entities. Inside a code span GitHub shows an entity as it is, the
    reader would see &lt;?php, and there it is not needed, a code span never
    renders HTML. So the text between backticks is left as it is, but only
    when the backticks pair up plainly, one by one. Anything else, an odd
    count, a double backtick or an escaped one, is escaped everywhere.
    """
    if text is None:
        return ""
    text = str(text).replace("\r", " ").replace("\n", " ")
    parts = text.split("`")
    plain = (len(parts) % 2 == 1) and ("``" not in text) and ("\\`" not in text)
    for i, part in enumerate(parts):
        if not (plain and i % 2 == 1):
            parts[i] = part.replace("<", "&lt;").replace(">", "&gt;")
    return "`".join(parts).strip()


def code(text):
    """Text shown as a code span, as it is, it can never leave the span."""
    if text is None:
        return ""
    text = str(text).replace("\r", " ").replace("\n", " ").replace("`", "'").strip()
    return "`%s`" % text if text else ""


def location(finding):
    where = code(finding.get("file"))
    if not where:
        return ""
    line = finding.get("line") or 0
    return "%s:%d`" % (where[:-1], line) if line else where


def render(report):
    plugin_id = escape(report.get("pluginId", "unknown"))
    errors = [f for f in report["findings"] if f["severity"] == "error"]
    warnings = [f for f in report["findings"] if f["severity"] == "warning"]
    infos = [f for f in report["findings"] if f["severity"] == "info"]

    lines = [MARKER]

    if errors:
        lines.append("## Plugin check failed — `%s`" % plugin_id)
    elif warnings:
        lines.append("## Plugin check passed with warnings — `%s`" % plugin_id)
    else:
        lines.append("## Plugin check passed — `%s`" % plugin_id)

    lines.append("")
    lines.append(summary(len(errors), len(warnings), len(infos)))
    lines.append("")

    for severity, group in (("error", errors), ("warning", warnings), ("info", infos)):
        if not group:
            continue
        lines.append("### %s" % TITLES[severity])
        lines.append("")
        # The same rule firing twice would otherwise repeat its whole paragraph
        # of advice, which buries the findings themselves
        seen = set()
        for finding in group:
            lines.extend(block(finding, seen))

    passed = report.get("passed") or []
    if passed:
        lines.append("---")
        lines.append(" · ".join("✅ %s" % escape(p) for p in passed))
        lines.append("")

    lines.append("Run the same checks locally:")
    lines.append("")
    lines.append("```")
    lines.append("python3 .github/scripts/analyze.py plugins/%s.json" % plugin_id)
    lines.append("```")

    return "\n".join(lines) + "\n"


def block(finding, seen=None):
    """One finding: what is wrong, the values it is about, what to do.

    Keeping those three apart is the whole point. A finding that reads as one
    long sentence with two quoted paragraphs inside it cannot be scanned, and
    the reader has to work out for themselves which half they are supposed to
    change.
    """
    where = location(finding)
    message = escape(finding["message"])
    head = "**%s — %s**" % (where, message) if where else "**%s**" % message

    lines = ["%s &nbsp;%s" % (head, code(finding["code"])), ""]

    for label, value in finding.get("detail") or []:
        lines.append("- %s — %s" % (code(label), escape(value)))
    if finding.get("detail"):
        lines.append("")

    hint = escape(finding.get("hint"))
    if hint and (seen is None or hint not in seen):
        if seen is not None:
            seen.add(hint)
        lines.append(hint)
        lines.append("")

    return lines


def summary(errors, warnings, infos):
    if not errors and not warnings:
        return "Everything checks out. A maintainer will take it from here."

    parts = []
    if errors:
        parts.append("**%d error%s**" % (errors, "" if errors == 1 else "s"))
    if warnings:
        parts.append("**%d warning%s**" % (warnings, "" if warnings == 1 else "s"))
    if infos:
        parts.append("%d suggestion%s" % (infos, "" if infos == 1 else "s"))

    text = ", ".join(parts) + "."
    if errors:
        text += " Push a fix and this comment updates automatically."
    else:
        text += " Nothing here blocks the merge."
    return text


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else "report.json"
    with open(source) as fh:
        sys.stdout.write(render(json.load(fh)))
