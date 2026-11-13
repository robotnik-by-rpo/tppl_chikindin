import sys
import os

class Tokenizer:
    __KEY_WORDS = {"if", "else", "while", "return", "for", "def"}
    __TWO_CHAR_OPS = {"==", "<=", ">="}
    __ONE_CHAR_OPS = set("+-*/=<>")
    __SEPARATIONS = set("(){};,")
    
    def __init__(self):
        self.pos = 0
        self.line = 1
        self.col = 1
        self.file_name = ""
        
    def tokenize(self, file_name: str) -> None:
        self.file_name = file_name
        with open(self.file_name, "r", encoding="utf-8") as file:
            self.src = file.read()
        n = len(self.src)
        while self.pos < n:
            c = self.src[self.pos]

            if c in " \t\r":
                self.__advance_char()
                continue

            if c == "#":
                while self.pos < n and self.src[self.pos] != "\n":
                    self.__advance_char()
                continue

            if c == "\n":
                self.__advance_char()
                continue

            start_line, start_col = self.line, self.col
            kind, text = self.__scan_token()
            print(f"({kind}, {text}, {start_line}:{start_col})")

    def __peek(self, offset: int = 0) -> str:
        i = self.pos + offset
        return self.src[i] if i < len(self.src) else ""

    def __advance_char(self) -> str:
        
        c = self.src[self.pos]
        self.pos += 1
        if c == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return c

    def __output_error(self, 
                       line: int, 
                       col: int,
                       msg: str) -> None:
        print(f"{self.file_name}:{line}:{col}: lexical: {msg}", file=sys.stderr)
        sys.exit(1)

    def __scan_token(self):
        c = self.__peek()

        if c.isalpha() or c == "_":
            start = self.pos
            while True:
                ch = self.__peek()
                if ch and (ch.isalnum() or ch == "_"):
                    self.__advance_char()
                else:
                    break
            text = self.src[start:self.pos]
            kind = "KEYWORD" if text in self.__KEY_WORDS else "IDENT"
            return kind, text
        
        if c.isdigit():
            start = self.pos
            while self.__peek().isdigit():
                self.__advance_char()
            if self.__peek() == "." and self.__peek(1).isdigit():
                self.__advance_char()
                while self.__peek().isdigit():
                    self.__advance_char()
                return "FLOAT", self.src[start:self.pos]
            return "INT", self.src[start:self.pos]

        if c == '"':
            start_line, start_col = self.line, self.col
            self.__advance_char()
            start = self.pos
            while True:
                ch = self.__peek()
                if ch == "":
                    self.__output_error(start_line, start_col,
                                "unterminated string literal")
                if ch == '"':
                    text = self.src[start:self.pos]
                    self.__advance_char()
                    return "STRING", text
                self.__advance_char()

        two = self.src[self.pos:self.pos + 2]
        if two in self.__TWO_CHAR_OPS:
            self.__advance_char()
            self.__advance_char()
            return "OP", two

        if c in self.__ONE_CHAR_OPS:
            self.__advance_char()
            return "OP", c

        if c in self.__SEPARATIONS:
            self.__advance_char()
            return "SEP", c

        self.__output_error(self.line, self.col, f"unexpected character '{c}'")



def main(argv_=None):
    if argv_ is None:
        argv_ = sys.argv
    
    if len(argv_) == 2:
        if argv_[1] != "-h":
            t = Tokenizer()
            file_name = argv_[1].strip()
            if os.path.exists(file_name):
                t.tokenize(file_name)
            else:
                print("File doesn't exist", file=sys.stderr)
                sys.exit(2)
        else:
            print(
"""Tokenizer. Examples for input:
python main.py our_file
""")
    else:
        print("Wrong arguments. You should call tokenizer with flag -h",
              file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__": # pragma: no cover
    main()
