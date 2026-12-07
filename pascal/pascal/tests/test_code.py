import io
import json
import sys
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

import pytest

from lexer.lexer import Lexer, LexerError, Token, TokenType
from parser.parser import Parser, ParserError
from interpreter.interpreter import (
    Interpreter,
    RuntimeError_,
    Scope,
    format_result,
)
from ast_nodes.ast_nodes import Number, UnaryOp
from main import run_source, main


EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _run(source: str, filename: str = "t.pas"):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = run_source(source, filename)
    return code, out.getvalue().strip(), err.getvalue().strip()


def _run_file(name: str):
    return _run((EXAMPLES / name).read_text(encoding="utf-8"), name)


def test_programs():
    assert _run_file("empty.pas")[0] == 0
    code, out, _ = _run_file("arif.pas")
    assert code == 0 and json.loads(out) == {"x": 17, "y": 11.0}
    code, out, _ = _run_file("outer_region.pas")
    assert code == 0 and json.loads(out) == {"x": 2, "z": 2}
    code, out, _ = _run_file("unary.pas")
    assert code == 0 and json.loads(out) == {"a": -3.5, "b": -6}
    code, out, _ = _run_file("literals.pas")
    assert code == 0 and json.loads(out)["c"] == 0.25
    code, out, _ = _run_file("nested_block.pas")
    assert code == 0 and json.loads(out) == {"x": 11, "y": 2}


def test_errors():
    assert _run("BEGIN x := 1 @ 2 END.")[0] == 1
    assert "syntax" in _run_file("point_s.pas")[2]
    assert "undefined" in _run_file("undefune.pas")[2]
    assert "division by zero" in _run_file("zero.pas")[2]
    with pytest.raises(LexerError):
        Lexer("x : 1").tokenize()
    with pytest.raises(ParserError):
        Parser(Lexer("BEGIN END. x").tokenize()).parse()
    with pytest.raises(ParserError):
        Parser(Lexer("BEGIN x := END.").tokenize()).parse()


def test_main_ok(tmp_path):
    f = tmp_path / "p.pas"
    f.write_text("BEGIN x := 1 END.", encoding="utf-8")
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        assert main(["main.py", str(f)]) == 0
    assert '"x": 1' in out.getvalue()


def test_main_bad_args():
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        with pytest.raises(SystemExit) as ei:
            main(["main.py"])
        assert ei.value.code == 2


def test_main_missing_file():
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        assert main(["main.py", "Z:/no/such.pas"]) == 1


def test_edge():
    assert "ID" in repr(Token(TokenType.ID, "x", 1, 1))
    assert Lexer("")._advance() == ""
    p = Parser(Lexer("BEGIN END.").tokenize())
    p.pos = len(p.tokens)
    assert p._current().type == TokenType.EOF
    interp, scope = Interpreter(), Scope()
    with pytest.raises(RuntimeError_):
        interp._apply_binop("%", 1, 2, 1, 1)
    with pytest.raises(RuntimeError_):
        interp._eval_expr(UnaryOp("!", Number(1)), scope)
    assert format_result({}) == "{}"

def test_parser_unexpected_tokens_after_dot():
    tokens = Lexer("BEGIN END. x").tokenize()
    with pytest.raises(ParserError, match="unexpected tokens"):
        Parser(tokens).parse()


def test_parser_expected_semi_before_end():
    tokens = Lexer("BEGIN a := 1 b := 2 END.").tokenize()
    with pytest.raises(ParserError, match="expected ';'"):
        Parser(tokens).parse()


def test_parser_expected_end():
    tokens = Lexer("BEGIN a := 1").tokenize()
    with pytest.raises(ParserError, match="expected END"):
        Parser(tokens).parse()


def test_parser_expect_wrong_token():
    tokens = Lexer("BEGIN END.").tokenize()
    p = Parser(tokens)
    with pytest.raises(ParserError):
        p._expect(TokenType.ID)


def test_parser_peek_past_end():
    tokens = Lexer("BEGIN END.").tokenize()
    p = Parser(tokens)
    p.pos = len(tokens)
    tok = p._peek(0)
    assert tok.type == TokenType.EOF


def test_parser_advance_on_eof():
    tokens = Lexer("BEGIN END.").tokenize()
    p = Parser(tokens)
    p.pos = len(tokens) - 1
    t1 = p._advance()
    t2 = p._advance()  
    assert t1.type == TokenType.EOF
    assert t2.type == TokenType.EOF


def test_main_no_argv_uses_sys_argv(monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py", "-h"])
    _ = main(None)

def test_main_wrong_args(capsys):
    with pytest.raises(SystemExit) as ei:
        main(["prog"])
    assert ei.value.code == 2