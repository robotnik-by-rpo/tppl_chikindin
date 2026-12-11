from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional


class TokenType(Enum):
    BEGIN = auto()
    END = auto()
    ID = auto()
    NUMBER = auto()
    PLUS = auto()
    MINUS = auto()
    MUL = auto()
    DIV = auto()
    ASSIGN = auto()
    SEMI = auto()
    LPAREN = auto()
    RPAREN = auto()
    DOT = auto()
    EOF = auto()
    MOD = auto()
    PRINT = auto() 


@dataclass
class Token:
    type: TokenType
    value: Optional[object] 
    line: int
    column: int
    lexeme: str = ""

    def __repr__(self) -> str:
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"


class LexerError(Exception):
    def __init__(self, 
                 filename: str, 
                 line: int, 
                 column: int, 
                 message: str):
        self.filename = filename
        self.line = line
        self.column = column
        self.message = message
        super().__init__(f"{filename}:{line}:{column}: lexical: {message}")


class Lexer:
    def __init__(self, 
                 source: str, 
                 filename: str = "<stdin>"):
        self.source = source
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.column = 1
        self.length = len(source)

    def _peek(self, offset: int = 0) -> str:
        i = self.pos + offset
        return self.source[i] if i < self.length else ""

    def _advance(self) -> str:
        if self.pos >= self.length:
            return ""
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return ch

    def _error(self, 
               message: str, 
               line: Optional[int] = None, 
               column: Optional[int] = None) -> None:
        raise LexerError(
            self.filename,
            line if line is not None else self.line,
            column if column is not None else self.column,
            message,
        )

    def tokenize(self) -> List[Token]:
        tokens: List[Token] = []
        while True:
            token = self._next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens

    def _next_token(self) -> Token:
        while True:
            ch = self._peek()
            if ch == "":
                return Token(TokenType.EOF, None, self.line, self.column, "")
            if ch in " \t\r\n":
                self._advance()
                continue
            break

        start_line, start_col = self.line, self.column
        ch = self._peek()

        
        if ch.isalpha() or ch == "_":
            return self._read_identifier(start_line, start_col)

        if ch.isdigit():
            return self._read_number(start_line, start_col)

        if ch == ":":
            self._advance()
            if self._peek() == "=":
                self._advance()
                return Token(TokenType.ASSIGN, ":=", start_line, start_col, ":=")
            self._error(f"unexpected character ':'", start_line, start_col)

        single = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.MUL,
            "/": TokenType.DIV,
            ";": TokenType.SEMI,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            ".": TokenType.DOT,
            "%": TokenType.MOD,
        }
        if ch in single:
            self._advance()
            return Token(single[ch], ch, start_line, start_col, ch)

        self._error(f"unexpected character '{ch}'", start_line, start_col)

    def _read_identifier(self, 
                         start_line: int, 
                         start_col: int) -> Token:
        start = self.pos
        while True:
            ch = self._peek()
            if ch and (ch.isalnum() or ch == "_"):
                self._advance()
            else:
                break
        text = self.source[start:self.pos]
        upper = text.upper()
        if upper == "BEGIN":
            return Token(TokenType.BEGIN, "BEGIN", start_line, start_col, text)
        if upper == "END":
            return Token(TokenType.END, "END", start_line, start_col, text)
        if upper == "PRINT":
            return Token(TokenType.PRINT, "PRINT", start_line, start_col, text)
        return Token(TokenType.ID, text, start_line, start_col, text)

    def _read_number(self, 
                     start_line: int, 
                     start_col: int) -> Token:
        start = self.pos
        while self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            self._advance()
            while self._peek().isdigit():
                self._advance()
            text = self.source[start:self.pos]
            value = float(text)
            return Token(TokenType.NUMBER, value, start_line, start_col, text)
        text = self.source[start:self.pos]
        value = int(text)
        return Token(TokenType.NUMBER, value, start_line, start_col, text)