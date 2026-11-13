import pytest
from pathlib import Path
from plib import Tokenizer, main
import sys

def run_tokenizer(tmp_path, code, capsys):
    f = tmp_path / "input.txt"
    f.write_text(code, encoding="utf-8")
    Tokenizer().tokenize(str(f))
    out, err = capsys.readouterr()
    return out, err


def test_all_token_kinds(tmp_path, capsys):
    code = (
        'if ifx a1_b x = 42 3.14 "hi" == <= >= + - * / < > '
        '( ) { } , ;\n'
        ' x  # comment here\n'
    )
    out, _ = run_tokenizer(tmp_path, code, capsys)
    pairs = [
        (ln.split(",")[0][1:], ln.split(",")[1].strip())
        for ln in out.strip().splitlines()
    ]
    for expected in [
        ("KEYWORD", "if"), ("IDENT", "ifx"), ("IDENT", "a1_b"),
        ("INT", "42"), ("FLOAT", "3.14"), ("STRING", "hi"),
        ("OP", "=="), ("OP", "<="), ("OP", ">="), ("SEP", ";"),
    ]:
        assert expected in pairs


def test_int_then_dot_is_error(tmp_path, capsys):
    f = tmp_path / "input.txt"
    f.write_text("2. x", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        Tokenizer().tokenize(str(f))
    assert e.value.code == 1
    out, err = capsys.readouterr()
    assert "(INT, 2, 1:1)" in out
    assert "unexpected character '.'" in err


def test_unterminated_string(tmp_path, capsys):
    f = tmp_path / "input.txt"
    f.write_text('a "abc', encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        Tokenizer().tokenize(str(f))
    assert e.value.code == 1
    _, err = capsys.readouterr()
    assert ":1:3: lexical: unterminated string literal" in err


def test_unexpected_char(tmp_path, capsys):
    f = tmp_path / "input.txt"
    f.write_text("a @ b", encoding="utf-8")
    with pytest.raises(SystemExit) as e:
        Tokenizer().tokenize(str(f))
    assert e.value.code == 1
    _, err = capsys.readouterr()
    assert ":1:3: lexical: unexpected character '@'" in err


def test_positions_multiline(tmp_path, capsys):
    out, _ = run_tokenizer(tmp_path, "a\n# c\n  b\n", capsys)
    assert "(IDENT, a, 1:1)" in out
    assert "(IDENT, b, 3:3)" in out


def test_main_help(capsys):
    main(["main.py", "-h"])
    out, _ = capsys.readouterr()
    assert "Tokenizer" in out


def test_main_bad_args(capsys):
    with pytest.raises(SystemExit) as e:
        main(["main.py"])
    assert e.value.code == 2
    _, err = capsys.readouterr()
    assert "Wrong arguments" in err

    with pytest.raises(SystemExit) as e:
        main(["main.py", "a", "b"])
    assert e.value.code == 2
    _, err = capsys.readouterr()
    assert "Wrong arguments" in err


def test_main_no_args_uses_sys_argv(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py", "-h"])
    main()
    out, _ = capsys.readouterr()
    assert "Tokenizer" in out

def test_main_missing_file(tmp_path, capsys):
    with pytest.raises(SystemExit) as e:
        main(["main.py", str(tmp_path / "nope.txt")])
    assert e.value.code == 2
    _, err = capsys.readouterr()
    assert "File doesn't exist" in err

def test_main_success(tmp_path, capsys):
    f = tmp_path / "input.txt"
    f.write_text("x = 1", encoding="utf-8")
    main(["main.py", str(f)])
    out, _ = capsys.readouterr()
    assert "(IDENT, x, 1:1)" in out