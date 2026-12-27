"""Builds a diff that `git apply` understands from old and new code."""

import difflib


def make_diff(path: str, old: str | None, new: str) -> str:
    """Compare two versions of a file. Use old=None for a new file."""
    is_new_file = old is None
    # Git needs a tab after a file name that has spaces in it.
    name_end = "\t" if " " in path else ""

    lines = difflib.unified_diff(
        _split_lines(old or ""),
        _split_lines(new),
        fromfile="/dev/null" if is_new_file else f"a/{path}{name_end}",
        tofile=f"b/{path}{name_end}",
    )
    body = "".join(
        line if line.endswith("\n") else f"{line}\n\\ No newline at end of file\n"
        for line in lines
    )
    if not body:
        return ""

    header = f"diff --git a/{path} b/{path}\n"
    if is_new_file:
        header += "new file mode 100644\n"
    return header + body


def _split_lines(text: str) -> list[str]:
    """Split only at \\n, as Git does, and keep the \\n on each line."""
    parts = text.split("\n")
    lines = [part + "\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines
