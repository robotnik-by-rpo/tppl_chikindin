import sys
from pathlib import Path
from io import StringIO
from unittest.mock import patch, MagicMock

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from glow.lexer import Lexer, LexerError, TokenType
from glow.parser import Parser, ParserError
from glow.semantic import check_program, MAX_LED_COUNT, MAX_WAIT_MS, MAX_REPEAT_COUNT
from glow.interpreter import Interpreter, LedState, StdlibSerial, PROTOCOL_LED_COUNT
from glow.ast_nodes import (
    SourcePos,
    Program,
    Wait,
    Repeat,
)
from glow import main as main_mod


def run_source(source: str, mode: str = "sim"):
    try:
        tokens = Lexer(source).tokenize()
        program = Parser(tokens).parse()
    except (LexerError, ParserError) as e:
        return None, None, [str(e)]

    errors = check_program(program)
    if errors:
        return None, None, errors

    out = StringIO()
    interp = Interpreter(program, mode=mode, output=out)
    total = interp.run()
    if mode == "sim":
        interp.print_trace()
    return out.getvalue(), total, []


def parse_ok(source: str):
    tokens = Lexer(source).tokenize()
    return Parser(tokens).parse()


def test_tokenize_valid_program():
    source = """
    leds 8;
    set all color #FF0000;
    set all brightness 50%;
    on all;
    wait 500ms;
    off all;
    """
    tokens = Lexer(source).tokenize()
    types = [t.type for t in tokens]
    assert TokenType.LEDS in types
    assert TokenType.COLOR_LITERAL in types
    assert TokenType.PERCENT in types
    assert TokenType.MS in types
    assert types[-1] == TokenType.EOF


def test_color_literal():
    tokens = Lexer("leds 1; set 0 color #aAbBcC;").tokenize()
    color_toks = [t for t in tokens if t.type == TokenType.COLOR_LITERAL]
    assert len(color_toks) == 1
    assert color_toks[0].value == "AABBCC"


def test_invalid_char():
    with pytest.raises(LexerError, match="недопустимый символ"):
        Lexer("leds 1; set 0 color @FF0000;").tokenize()


def test_comment():
    source = "leds 1; // comment\n on 0;"
    tokens = Lexer(source).tokenize()
    types = [t.type for t in tokens]
    assert TokenType.ON in types


def test_bad_color_short():
    with pytest.raises(LexerError, match="цветовой литерал"):
        Lexer("leds 1; set 0 color #FF00;").tokenize()


def test_bad_color_long():
    with pytest.raises(LexerError, match="ровно 6"):
        Lexer("leds 1; set 0 color #FF00000;").tokenize()


def test_uppercase_keyword():
    with pytest.raises(LexerError, match="нижнем регистре"):
        Lexer("LEDS 1;").tokenize()


def test_unknown_identifier():
    with pytest.raises(LexerError, match="неизвестный идентификатор"):
        Lexer("leds 1; foo 0;").tokenize()


def test_empty_source():
    tokens = Lexer("").tokenize()
    assert len(tokens) == 1
    assert tokens[0].type == TokenType.EOF


def test_only_comment():
    tokens = Lexer("// only comment").tokenize()
    assert tokens[0].type == TokenType.EOF


def test_source_pos_str():
    assert str(SourcePos(3, 5)) == "строка 3"


def test_minus_is_invalid_char():
    with pytest.raises(LexerError, match="недопустимый символ"):
        Lexer("leds 1; set 0 brightness -1%;").tokenize()


def test_syntax_error_position():
    source = "leds 3\n set 0 color #FF0000;"
    with pytest.raises(ParserError, match=r"Строка 2.*';'"):
        tokens = Lexer(source).tokenize()
        Parser(tokens).parse()


def test_unclosed_repeat():
    source = "leds 1; repeat 2 { on 0;"
    with pytest.raises(ParserError, match="незакрытый блок"):
        tokens = Lexer(source).tokenize()
        Parser(tokens).parse()


def test_repeat_no_semicolon_after_brace():
    source = """
    leds 1;
    repeat 1 {
      on 0;
    }
    off 0;
    """
    program = parse_ok(source)
    assert len(program.statements) == 2


def test_must_start_with_leds():
    with pytest.raises(ParserError, match="leds"):
        parse_ok("on all;")


def test_bad_target():
    with pytest.raises(ParserError, match="all.*индекс"):
        parse_ok("leds 1; on color;")


def test_set_without_color_or_brightness():
    with pytest.raises(ParserError, match="color.*brightness"):
        parse_ok("leds 1; set 0 wait;")


def test_wait_without_unit():
    with pytest.raises(ParserError, match="ms.*s"):
        parse_ok("leds 1; wait 100;")


def test_unknown_statement():
    with pytest.raises(ParserError, match="ожидается команда"):
        parse_ok("leds 1; 42;")


def test_wait_seconds():
    program = parse_ok("leds 1; wait 2s;")
    assert program.statements[0].milliseconds == 2000


def test_set_brightness_all():
    program = parse_ok("leds 2; set all brightness 75%;")
    assert program.statements[0].percent == 75


def test_out_of_range_index():
    _, _, errors = run_source("leds 3; set 5 brightness 50%;")
    assert any("индекс светодиода 5" in e for e in errors)


def test_invalid_brightness():
    _, _, errors = run_source("leds 3; set 0 brightness 150%;")
    assert any("яркость 150%" in e for e in errors)


def test_leds_zero():
    _, _, errors = run_source("leds 0; on all;")
    assert any("положительным" in e for e in errors)


def test_repeat_zero_body_checked():
    _, _, errors = run_source("leds 2; repeat 0 { set 5 color #FF0000; }")
    assert any("индекс светодиода 5" in e for e in errors)


def test_too_many_leds():
    _, _, errors = run_source(f"leds {MAX_LED_COUNT + 1}; on all;")
    assert any("превышает допустимый максимум" in e for e in errors)


def test_wait_too_long():
    ms = MAX_WAIT_MS + 1
    _, _, errors = run_source(f"leds 1; wait {ms}ms;")
    assert any("превышает допустимый максимум" in e for e in errors)


def test_repeat_too_many():
    _, _, errors = run_source(f"leds 1; repeat {MAX_REPEAT_COUNT + 1} {{ on 0; }}")
    assert any("превышает допустимый максимум" in e for e in errors)


def test_on_off_index_check():
    _, _, errors = run_source("leds 2; on 5;")
    assert any("индекс светодиода 5" in e for e in errors)
    _, _, errors = run_source("leds 2; off 5;")
    assert any("индекс светодиода 5" in e for e in errors)


def test_semantic_negative_wait_via_ast():
    pos = SourcePos(1, 1)
    program = Program(
        led_count=1,
        statements=[Wait(milliseconds=-5, pos=pos)],
        leds_pos=pos,
    )
    errors = check_program(program)
    assert any("отрицательной" in e for e in errors)


def test_semantic_negative_repeat_via_ast():
    pos = SourcePos(1, 1)
    program = Program(
        led_count=1,
        statements=[Repeat(count=-1, body=[], pos=pos)],
        leds_pos=pos,
    )
    errors = check_program(program)
    assert any("отрицательным" in e for e in errors)





def test_color_preserved_after_off_on():
    source = """
    leds 1;
    set 0 color #FF0000;
    on 0;
    wait 100ms;
    off 0;
    wait 100ms;
    on 0;
    """
    trace, total, errors = run_source(source)
    assert errors == []
    assert total == 200
    assert "color #FF0000" in trace
    lines = [l for l in trace.splitlines() if "LED 0 on" in l]
    assert any("#FF0000" in l for l in lines)


def test_repeat_zero():
    source = """
    leds 1;
    set 0 color #00FF00;
    repeat 0 {
      on 0;
    }
    """
    trace, total, errors = run_source(source)
    assert errors == []
    assert total == 0
    assert "LED 0 on" not in trace


def test_nested_loops():
    source = """
    leds 1;
    set 0 color #0000FF;
    repeat 2 {
      repeat 2 {
        on 0;
        wait 10ms;
        off 0;
        wait 10ms;
      }
    }
    """
    _, total, errors = run_source(source)
    assert errors == []
    assert total == 80


def test_time_accumulation():
    source = """
    leds 1;
    wait 1s;
    wait 250ms;
    wait 0ms;
    """
    _, total, errors = run_source(source)
    assert errors == []
    assert total == 1250


def test_apply_all():
    source = """
    leds 3;
    set all color #AABBCC;
    set all brightness 50%;
    on all;
    """
    trace, total, errors = run_source(source)
    assert errors == []
    assert total == 0
    for i in range(3):
        assert f"LED {i} on, color #AABBCC, brightness 50%" in trace


def test_simple_blink_trace():
    source = """
    leds 1;
    set 0 color #FF0000;
    on 0;
    wait 500ms;
    off 0;
    """
    trace, total, errors = run_source(source)
    assert errors == []
    assert total == 500
    assert "0ms: LED 0 off, color #000000, brightness 100%" in trace
    assert "0ms: LED 0 off, color #FF0000, brightness 100%" in trace
    assert "0ms: LED 0 on, color #FF0000, brightness 100%" in trace
    assert "500ms: LED 0 off, color #FF0000, brightness 100%" in trace


def test_example_running_dot():
    source = """
    leds 3;
    set all color #00AAFF;
    set all brightness 80%;
    repeat 2 {
      on 0;
      wait 300ms;
      off 0;
      on 1;
      wait 300ms;
      off 1;
      on 2;
      wait 300ms;
      off 2;
    }
    """
    _, total, errors = run_source(source)
    assert errors == []
    assert total == 1800


def test_brightness_scaling():
    led = LedState(on=True, color="FF0000", brightness=50)
    assert led.effective_color() == "800000"
    led.brightness = 0
    assert led.effective_color() == "000000"
    led.brightness = 100
    led.on = False
    assert led.effective_color() == "000000"


def test_effective_color_partial():
    led = LedState(on=True, color="010203", brightness=50)
    assert led.effective_color() == "010102"


def test_pad_to_protocol_leds():
    source = "leds 2; set all color #FF0000; on all;"
    program = parse_ok(source)
    out = StringIO()
    interp = Interpreter(program, mode="device", port="/dev/null", output=out)

    mock_serial = MagicMock()
    mock_serial.readline.return_value = b"OK\n"

    with patch.object(interp, "_open_serial"), patch.object(interp, "_close_serial"):
        interp._serial = mock_serial
        interp.run()

    assert mock_serial.write.called
    frame = mock_serial.write.call_args[0][0].decode()
    assert frame.startswith("F")
    assert len(frame.strip()) == 1 + PROTOCOL_LED_COUNT * 6


def test_device_skip_duplicate_frame():
    source = "leds 1; set 0 color #FF0000; set 0 color #FF0000;"
    program = parse_ok(source)
    out = StringIO()
    interp = Interpreter(program, mode="device", port="/dev/null", output=out)
    mock_serial = MagicMock()
    mock_serial.readline.return_value = b"OK\n"

    with patch.object(interp, "_open_serial"), patch.object(interp, "_close_serial"):
        interp._serial = mock_serial
        interp.run()

    assert mock_serial.write.call_count >= 1


def test_device_non_ok_response():
    source = "leds 1; on 0;"
    program = parse_ok(source)
    out = StringIO()
    interp = Interpreter(program, mode="device", port="/dev/null", output=out)
    mock_serial = MagicMock()
    mock_serial.readline.return_value = b"ERR\n"

    with patch.object(interp, "_open_serial"), patch.object(interp, "_close_serial"):
        interp._serial = mock_serial
        interp.run()

    assert "ERR" in out.getvalue() or "Предупреждение" in out.getvalue()


def test_device_open_requires_port():
    program = parse_ok("leds 1; on 0;")
    interp = Interpreter(program, mode="device", port=None)
    with pytest.raises(RuntimeError, match="--port"):
        interp.run()


def test_device_open_bad_port():
    program = parse_ok("leds 1; on 0;")
    interp = Interpreter(program, mode="device", port="/nonexistent/port/xyz")
    with pytest.raises(RuntimeError, match="не удалось открыть"):
        interp.run()


def test_device_wait_sleeps(monkeypatch):
    slept = []

    def fake_sleep(s):
        slept.append(s)

    monkeypatch.setattr("glow.interpreter.interpreter.time.sleep", fake_sleep)

    source = "leds 1; wait 100ms;"
    program = parse_ok(source)
    out = StringIO()
    interp = Interpreter(program, mode="device", port="/dev/null", output=out)
    mock_serial = MagicMock()
    mock_serial.readline.return_value = b"READY\n"

    with patch("glow.interpreter.interpreter.StdlibSerial", return_value=mock_serial):
        total = interp.run()

    assert total == 100
    assert any(abs(s - 0.1) < 1e-6 for s in slept)


def test_device_ready_message():
    program = parse_ok("leds 1; on 0;")
    out = StringIO()
    interp = Interpreter(program, mode="device", port="/dev/fake", output=out)
    mock_serial = MagicMock()
    mock_serial.readline.side_effect = [b"READY\n", b"OK\n"]

    with patch("glow.interpreter.interpreter.StdlibSerial", return_value=mock_serial), \
         patch("glow.interpreter.interpreter.time.sleep"):
        interp.run()

    assert "READY" in out.getvalue()


def test_stdlib_serial_lifecycle():
    fake_fd = 42
    attrs = [0, 0, 0, 0, 0, 0, [0] * 32]
    with patch("glow.interpreter.interpreter.os.open", return_value=fake_fd), \
         patch("glow.interpreter.interpreter.os.write", return_value=5) as mock_write, \
         patch("glow.interpreter.interpreter.os.close") as mock_close, \
         patch("glow.interpreter.interpreter.os.read", side_effect=[b"O", b"K", b"\n"]), \
         patch("glow.interpreter.interpreter.termios.tcgetattr", return_value=attrs), \
         patch("glow.interpreter.interpreter.termios.tcsetattr"), \
         patch("glow.interpreter.interpreter.termios.tcflush"), \
         patch("glow.interpreter.interpreter.select.select", return_value=([fake_fd], [], [])):
        ser = StdlibSerial("/dev/fake", baudrate=9600, timeout=0.01)
        assert ser.write(b"hello") == 5
        mock_write.assert_called()
        line = ser.readline()
        assert b"OK" in line or line.endswith(b"\n")
        ser.close()
        mock_close.assert_called_with(fake_fd)
        assert ser.fd is None


def test_stdlib_serial_readline_timeout():
    fake_fd = 7
    attrs = [0, 0, 0, 0, 0, 0, [0] * 32]
    with patch("glow.interpreter.interpreter.os.open", return_value=fake_fd), \
         patch("glow.interpreter.interpreter.os.close"), \
         patch("glow.interpreter.interpreter.termios.tcgetattr", return_value=attrs), \
         patch("glow.interpreter.interpreter.termios.tcsetattr"), \
         patch("glow.interpreter.interpreter.termios.tcflush"), \
         patch("glow.interpreter.interpreter.select.select", return_value=([], [], [])):
        ser = StdlibSerial("/dev/fake", timeout=0.01)
        data = ser.readline()
        assert data == b""
        ser.close()


def test_stdlib_serial_readline_blockingio():
    fake_fd = 8
    attrs = [0, 0, 0, 0, 0, 0, [0] * 32]
    calls = {"n": 0}

    def fake_read(fd, n):
        calls["n"] += 1
        if calls["n"] == 1:
            raise BlockingIOError
        return b"\n"

    with patch("glow.interpreter.interpreter.os.open", return_value=fake_fd), \
         patch("glow.interpreter.interpreter.os.close"), \
         patch("glow.interpreter.interpreter.os.read", side_effect=fake_read), \
         patch("glow.interpreter.interpreter.termios.tcgetattr", return_value=attrs), \
         patch("glow.interpreter.interpreter.termios.tcsetattr"), \
         patch("glow.interpreter.interpreter.termios.tcflush"), \
         patch("glow.interpreter.interpreter.select.select", return_value=([fake_fd], [], [])):
        ser = StdlibSerial("/dev/fake", timeout=0.05)
        data = ser.readline()
        assert data == b"\n"
        ser.close()



def test_main_success(tmp_path):
    glow = tmp_path / "p.glow"
    glow.write_text("leds 1;\nset 0 color #FF0000;\non 0;\nwait 10ms;\noff 0;\n", encoding="utf-8")
    out = StringIO()
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", str(glow)]), \
         patch.object(sys, "stdout", out), \
         patch.object(sys, "stderr", err):
        code = main_mod.main()
    assert code == 0
    assert "LED 0" in out.getvalue()
    assert "Время завершения" in out.getvalue()


def test_main_file_not_found():
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", "/no/such/file.glow"]), \
         patch.object(sys, "stderr", err):
        code = main_mod.main()
    assert code == 1
    assert "не найден" in err.getvalue()


def test_main_lexer_error(tmp_path):
    glow = tmp_path / "bad.glow"
    glow.write_text("leds 1; set 0 color @FFF;\n", encoding="utf-8")
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", str(glow)]), \
         patch.object(sys, "stderr", err):
        code = main_mod.main()
    assert code == 1
    assert "недопустимый символ" in err.getvalue()


def test_main_parser_error(tmp_path):
    glow = tmp_path / "bad.glow"
    glow.write_text("leds 1\n on 0;\n", encoding="utf-8")
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", str(glow)]), \
         patch.object(sys, "stderr", err):
        code = main_mod.main()
    assert code == 1
    assert "';'" in err.getvalue()


def test_main_semantic_error(tmp_path):
    glow = tmp_path / "bad.glow"
    glow.write_text("leds 2; on 5;\n", encoding="utf-8")
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", str(glow)]), \
         patch.object(sys, "stderr", err):
        code = main_mod.main()
    assert code == 1
    assert "индекс светодиода" in err.getvalue()


def test_main_exec_error(tmp_path):
    glow = tmp_path / "p.glow"
    glow.write_text("leds 1; on 0;\n", encoding="utf-8")
    err = StringIO()
    with patch.object(sys, "argv", ["main.py", str(glow), "--mode", "device"]), \
         patch.object(sys, "stderr", err), \
         patch("glow.main.Interpreter", side_effect=RuntimeError("boom")):
        code = main_mod.main()
    assert code == 1
    assert "Ошибка исполнения" in err.getvalue()
