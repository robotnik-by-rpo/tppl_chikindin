from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional
from glow.ast_nodes import SourcePos


class TokenType(Enum):
    LEDS = auto()
    SET = auto()
    COLOR = auto()
    BRIGHTNESS = auto()
    ON = auto()
    OFF = auto()
    WAIT = auto()
    REPEAT = auto()
    ALL = auto()
    INTEGER = auto()
    COLOR_LITERAL = auto()
    PERCENT = auto()
    MS = auto()
    S = auto()
    LBRACE = auto()
    RBRACE = auto()
    SEMICOLON = auto()
    EOF = auto()


KEYWORDS = {
    "leds": TokenType.LEDS,
    "set": TokenType.SET,
    "color": TokenType.COLOR,
    "brightness": TokenType.BRIGHTNESS,
    "on": TokenType.ON,
    "off": TokenType.OFF,
    "wait": TokenType.WAIT,
    "repeat": TokenType.REPEAT,
    "all": TokenType.ALL,
    "ms": TokenType.MS,
    "s": TokenType.S,
}


@dataclass
class Token:
    type: TokenType
    value: str
    pos: SourcePos


class LexerError(Exception):
    def __init__(self, message: str, pos: SourcePos):
        self.message = message
        self.pos = pos
        super().__init__(f"Строка {pos.line}: {message}")


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.length = len(source)
        self.pos = 0
        self.line = 1
        self.column = 1

    def _current(self) -> Optional[str]:
        if self.pos >= self.length:
            return None
        return self.source[self.pos]

    def _peek(self, offset: int = 1) -> Optional[str]:
        idx = self.pos + offset
        if idx >= self.length:
            return None
        return self.source[idx]

    def _advance(self) -> Optional[str]:
        if self.pos >= self.length:
            return None
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _make_pos(self) -> SourcePos:
        return SourcePos(self.line, self.column)

    def _skip_whitespace_and_comments(self):
        while True:
            ch = self._current()
            if ch is None:
                return
            if ch in " \t\r\n":
                self._advance()
                continue
            if ch == "/" and self._peek() == "/":
                while self._current() is not None and self._current() != "\n":
                    self._advance()
                continue
            return

    def _read_integer(self) -> Token:
        start_pos = self._make_pos()
        digits = []
        while True:
            ch = self._current()
            if ch is not None and ch.isdigit():
                digits.append(ch)
                self._advance()
            else:
                break
        return Token(TokenType.INTEGER, "".join(digits), start_pos)

    def _read_color_literal(self) -> Token:
        start_pos = self._make_pos()
        self._advance()  
        hex_digits = []
        for _ in range(6):
            ch = self._current()
            if ch is None or not (
                ch.isdigit() or ("a" <= ch.lower() <= "f")
            ):
                raise LexerError(
                    "некорректный цветовой литерал: ожидается #RRGGBB",
                    start_pos,
                )
            hex_digits.append(ch.upper())
            self._advance()
        ch = self._current()
        if ch is not None and (ch.isdigit() or ("a" <= ch.lower() <= "f")):
            raise LexerError(
                "некорректный цветовой литерал: ожидается ровно 6 шестнадцатеричных цифр",
                start_pos,
            )
        return Token(TokenType.COLOR_LITERAL, "".join(hex_digits), start_pos)

    def _read_identifier_or_keyword(self) -> Token:
        start_pos = self._make_pos()
        chars = []
        while True:
            ch = self._current()
            if ch is not None and (ch.isalnum() or ch == "_"):
                chars.append(ch)
                self._advance()
            else:
                break
        text = "".join(chars)
        lower = text.lower()
        if lower in KEYWORDS:
            if text != lower:
                raise LexerError(
                    f"ключевое слово должно быть в нижнем регистре: '{text}'",
                    start_pos,
                )
            return Token(KEYWORDS[lower], text, start_pos)
        raise LexerError(f"неизвестный идентификатор: '{text}'", start_pos)

    def next_token(self) -> Token:
        self._skip_whitespace_and_comments()
        ch = self._current()
        if ch is None:
            return Token(TokenType.EOF, "", self._make_pos())

        pos = self._make_pos()

        if ch.isdigit():
            return self._read_integer()

        if ch == "#":
            return self._read_color_literal()

        if ch == "%":
            self._advance()
            return Token(TokenType.PERCENT, "%", pos)

        if ch == "{":
            self._advance()
            return Token(TokenType.LBRACE, "{", pos)

        if ch == "}":
            self._advance()
            return Token(TokenType.RBRACE, "}", pos)

        if ch == ";":
            self._advance()
            return Token(TokenType.SEMICOLON, ";", pos)

        if ch.isalpha() or ch == "_":
            return self._read_identifier_or_keyword()

        raise LexerError(f"недопустимый символ: '{ch}'", pos)

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while True:
            tok = self.next_token()
            tokens.append(tok)
            if tok.type == TokenType.EOF:
                break
        return tokens
