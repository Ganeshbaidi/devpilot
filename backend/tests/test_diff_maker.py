import subprocess

import pytest

from diff_maker import make_diff


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("a\nb\nc\n", "a\nB\nc\n"),
        ("a\nb", "a\nb\nc"),
        ("a\nb", "a\nb\n"),
        ("a\r\nb\r\n", "a\r\nB\r\n"),
        ("a\x0cb\nc\n", "a\x0cb\nC\n"),
        (None, "new file\n"),
        (None, "no newline at end"),
    ],
    ids=["edit", "no newline", "add newline", "windows", "odd char", "new", "new 2"],
)
@pytest.mark.parametrize("path", ["src/app.js", "my folder/app.js"])
def test_git_can_apply_the_diff(tmp_path, path, old, new):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    file = tmp_path / path
    if old is not None:
        file.parent.mkdir(parents=True)
        file.write_bytes(old.encode())

    subprocess.run(
        ["git", "-c", "core.autocrlf=false", "apply", "-"],
        cwd=tmp_path,
        input=make_diff(path, old, new).encode(),
        check=True,
    )
    assert file.read_bytes() == new.encode()


def test_no_diff_when_nothing_changed():
    assert make_diff("a.js", "same\n", "same\n") == ""
