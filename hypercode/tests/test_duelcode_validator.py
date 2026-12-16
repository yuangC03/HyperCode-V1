"""Regression tests for the Markdown validator in src/duelcode.

From hypercode/ with pytest and pytest-cov installed:
    python -m pytest tests/test_duelcode_validator.py --cov=src.duelcode.duelcode_validator \
        --cov-report=term-missing --cov-fail-under=80

Use only temporary UTF-8 files. The validator stores zero-based line offsets.
"""

import sys

import pytest

from src.duelcode.duelcode_validator import (
    DuelCodeValidator,
    Severity,
    main,
    print_validation_results,
)


TUTORIAL = """# A short lesson
## 🎯 Learning Objectives
## 📋 Before You Start
- [ ] Open a file.
- [ ] Write a line.
- [ ] Run the example.
## Part 1: Hello
"""


@pytest.fixture
def document(tmp_path):
    def create(text=TUTORIAL):
        path = tmp_path / "教程.md"
        path.write_text(text, encoding="utf-8")
        return DuelCodeValidator(str(path))

    return create


def test_complete_tutorial_can_pass_with_warnings(document):
    doc = document()
    assert doc.validate()
    assert all(r.severity == Severity.WARNING for r in doc.results)


@pytest.mark.parametrize("line, section", [
    (0, "Document title"),
    (1, "Learning Objectives"),
    (2, "Before You Start"),
    (6, "Part section"),
])
def test_missing_section_is_an_error(document, line, section):
    lines = TUTORIAL.splitlines()
    del lines[line]
    doc = document("\n".join(lines))
    doc.validate_structure()
    assert len(doc.results) == 1
    assert section in doc.results[0].message
    assert doc.results[0].severity == Severity.ERROR


def test_reversed_sections_report_the_earlier_line(document):
    lines = TUTORIAL.splitlines()
    lines[1], lines[2] = lines[2], lines[1]
    doc = document("\n".join(lines))
    doc.validate_structure()
    assert doc.results[0].line == 1
    assert "out of order" in doc.results[0].message


@pytest.mark.parametrize("text, fragment, severity, line", [
    ("## Too deep", "First heading", Severity.ERROR, 0),
    ("# One\n### Three", "jumps from 1 to 3", Severity.ERROR, 1),
    ("# lowercase", "capital letter", Severity.WARNING, 0),
    ("# Title.", "punctuation", Severity.WARNING, 0),
    ("# ", "cannot be empty", Severity.ERROR, 0),
    ("# One\n##   ", "cannot be empty", Severity.ERROR, 1),
    ("# One\n## \t", "cannot be empty", Severity.ERROR, 1),
])
def test_heading_diagnostics(document, text, fragment, severity, line):
    doc = document(text)
    doc.validate_headings()
    assert any(fragment in r.message and (r.severity, r.line) == (severity, line)
               for r in doc.results)


@pytest.mark.parametrize("language", ["Python", "JAVA", "javascript", "go", ""])
def test_nonempty_fence(document, language):
    doc = document(f"```{language}\nexample\n```")
    doc.validate_code_blocks()
    assert not doc.results


def test_unknown_language_and_empty_fence(document):
    doc = document("Intro\n```xyz\n```")
    doc.validate_code_blocks()
    assert [r.message for r in doc.results] == [
        "Unsupported code language: xyz", "Empty code block"
    ]
    assert all(r.line == 1 and r.severity == Severity.WARNING for r in doc.results)


def test_mixed_indentation_is_scoped_to_python(document):
    doc = document("```python\n    \tx\n```\n    \ty\n```go\n    \tz\n```")
    doc.validate_code_blocks()
    assert len(doc.results) == 1
    result = doc.results[0]
    assert (result.severity, result.line, result.col) == (Severity.ERROR, 1, 6)


@pytest.mark.parametrize("item", ["- [ ]", "    - [ ]   ", "- [ ]\t"])
def test_blank_item_is_reported_and_does_not_count(document, item):
    doc = document(TUTORIAL.replace("- [ ] Open a file.", item))
    assert not doc.validate()
    assert any(r.line == 3 and r.message == "Checklist item cannot be empty"
               and r.severity == Severity.ERROR for r in doc.results)
    assert any("at least 3" in r.message for r in doc.results)


def test_only_the_prerequisite_checklist_is_checked(document):
    doc = document(TUTORIAL.replace("Run the example.", "run") + "- [ ]\n")
    doc.validate_checklists()
    assert len(doc.results) == 2
    assert all(r.line == 5 and r.severity == Severity.WARNING for r in doc.results)


@pytest.mark.parametrize("body, empty", [("", True), ("\n```", True), ("Diagram", False)])
def test_visual_section(document, body, empty):
    doc = document("### 📊 Visual Representation\n" + body)
    doc.validate_visual_elements()
    assert bool(doc.results) is empty


@pytest.mark.parametrize("link", ["[See](#intro)", "[Read](guide.md)", "[A](https://example.org)"])
def test_valid_links(document, link):
    doc = document(link)
    doc.validate_links()
    assert not doc.results


def test_multiple_link_errors_on_one_line(document):
    doc = document("  [ ](guide) and [Read](a b)")
    doc.validate_links()
    assert [r.message for r in doc.results] == [
        "Link text cannot be empty", "URL contains spaces: a b"
    ]
    assert all(r.col == 3 and r.severity == Severity.ERROR for r in doc.results)


def test_output_groups_errors_before_warnings(document, capsys):
    doc = document("# lowercase\n[ ](a)")
    doc.validate_headings()
    doc.validate_links()
    print_validation_results(doc)
    output = capsys.readouterr().out
    assert output.index("ERRORS") < output.index("WARNINGS")
    assert "line 1:1" in output


def test_empty_report(document, capsys):
    print_validation_results(document())
    assert "No issues found" in capsys.readouterr().out


@pytest.mark.parametrize("problem", ["usage", "missing", "invalid"])
def test_cli_rejects_bad_input(document, problem, monkeypatch, capsys):
    path = document("").file_path
    args = {
        "usage": ([], "Usage:"),
        "missing": ([str(path.with_suffix(".missing"))], "not found"),
        "invalid": ([str(path)], "failed with errors"),
    }
    extra, expected = args[problem]
    monkeypatch.setattr(sys, "argv", ["validator", *extra])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 1
    assert expected in capsys.readouterr().out


def test_cli_accepts_warnings(document, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["validator", str(document().file_path)])
    main()
    assert "passed with warnings" in capsys.readouterr().out
