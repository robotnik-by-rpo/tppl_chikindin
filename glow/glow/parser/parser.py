from typing import List
from glow.lexer import Token, TokenType
from glow.ast_nodes import (
    SourcePos,
    Program,
    Statement,
    SetColor,
    SetBrightness,
    TurnOn,
    TurnOff,
    Wait,
    Repeat,
    Target,
    TargetAll,
    TargetIndex,
)


class ParserError(Exception):
    def __init__(self, message: str, pos: SourcePos):
        self.message = message
        self.pos = pos
        super().__init__(f"Строка {pos.line}: {message}")


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.index = 0

    def _current(self) -> Token:
        if self.index < len(self.tokens):
            return self.tokens[self.index]
        return self.tokens[-1]

    def _advance(self) -> Token:
        tok = self._current()
        if self.index < len(self.tokens) - 1:
            self.index += 1
        return tok

    def _expect(self, ttype: TokenType, msg: str) -> Token:
        tok = self._current()
        if tok.type != ttype:
            raise ParserError(msg, tok.pos)
        return self._advance()

    def parse(self) -> Program:
        leds_tok = self._expect(TokenType.LEDS, "программа должна начинаться с 'leds'")
        count_tok = self._expect(TokenType.INTEGER, "ожидается целое число после 'leds'")
        try:
            led_count = int(count_tok.value)
        except ValueError:
            raise ParserError("некорректное целое число", count_tok.pos)
        self._expect(TokenType.SEMICOLON, "ожидается ';' после количества светодиодов")

        statements: List[Statement] = []
        while self._current().type != TokenType.EOF:
            statements.append(self._parse_statement())

        return Program(led_count=led_count, statements=statements, leds_pos=leds_tok.pos)

    def _parse_statement(self) -> Statement:
        tok = self._current()
        if tok.type == TokenType.SET:
            return self._parse_set()
        if tok.type == TokenType.ON:
            return self._parse_on()
        if tok.type == TokenType.OFF:
            return self._parse_off()
        if tok.type == TokenType.WAIT:
            return self._parse_wait()
        if tok.type == TokenType.REPEAT:
            return self._parse_repeat()
        raise ParserError(
            f"ожидается команда (set/on/off/wait/repeat), получено '{tok.value}'",
            tok.pos,
        )

    def _parse_target(self) -> Target:
        tok = self._current()
        if tok.type == TokenType.ALL:
            self._advance()
            return TargetAll(pos=tok.pos)
        if tok.type == TokenType.INTEGER:
            self._advance()
            return TargetIndex(index=int(tok.value), pos=tok.pos)
        raise ParserError("ожидается 'all' или индекс светодиода", tok.pos)

    def _parse_set(self) -> Statement:
        set_tok = self._advance() 
        target = self._parse_target()
        next_tok = self._current()
        if next_tok.type == TokenType.COLOR:
            self._advance()
            color_tok = self._expect(
                TokenType.COLOR_LITERAL, "ожидается цветовой литерал #RRGGBB"
            )
            self._expect(TokenType.SEMICOLON, "ожидается ';' после set color")
            return SetColor(target=target, color=color_tok.value, pos=set_tok.pos)
        if next_tok.type == TokenType.BRIGHTNESS:
            self._advance()
            val_tok = self._expect(
                TokenType.INTEGER, "ожидается целое число яркости"
            )
            self._expect(TokenType.PERCENT, "ожидается '%' после значения яркости")
            self._expect(TokenType.SEMICOLON, "ожидается ';' после set brightness")
            return SetBrightness(
                target=target, percent=int(val_tok.value), pos=set_tok.pos
            )
        raise ParserError(
            "после target ожидается 'color' или 'brightness'", next_tok.pos
        )

    def _parse_on(self) -> TurnOn:
        on_tok = self._advance()
        target = self._parse_target()
        self._expect(TokenType.SEMICOLON, "ожидается ';' после on")
        return TurnOn(target=target, pos=on_tok.pos)

    def _parse_off(self) -> TurnOff:
        off_tok = self._advance()
        target = self._parse_target()
        self._expect(TokenType.SEMICOLON, "ожидается ';' после off")
        return TurnOff(target=target, pos=off_tok.pos)

    def _parse_wait(self) -> Wait:
        wait_tok = self._advance()
        val_tok = self._expect(TokenType.INTEGER, "ожидается целое число после 'wait'")
        unit_tok = self._current()
        if unit_tok.type == TokenType.MS:
            self._advance()
            ms = int(val_tok.value)
        elif unit_tok.type == TokenType.S:
            self._advance()
            ms = int(val_tok.value) * 1000
        else:
            raise ParserError("ожидается единица времени 'ms' или 's'", unit_tok.pos)
        self._expect(TokenType.SEMICOLON, "ожидается ';' после wait")
        return Wait(milliseconds=ms, pos=wait_tok.pos)

    def _parse_repeat(self) -> Repeat:
        repeat_tok = self._advance()
        count_tok = self._expect(
            TokenType.INTEGER, "ожидается целое число после 'repeat'"
        )
        self._expect(TokenType.LBRACE, "ожидается '{' после числа повторений")
        body: List[Statement] = []
        while self._current().type != TokenType.RBRACE:
            if self._current().type == TokenType.EOF:
                raise ParserError("незакрытый блок repeat: ожидается '}'", self._current().pos)
            body.append(self._parse_statement())
        self._advance()
        return Repeat(count=int(count_tok.value), body=body, pos=repeat_tok.pos)
