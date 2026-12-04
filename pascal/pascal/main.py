import sys
from lexer.lexer import Lexer, LexerError
from parser.parser import Parser, ParserError
from interpreter.interpreter import Interpreter, RuntimeError_, format_result

def run_source(source: str, filename: str) -> int:
    try:
        lexer = Lexer(source, filename)
        tokens = lexer.tokenize()
        parser = Parser(tokens, filename)
        program = parser.parse()
        interp = Interpreter(filename)
        result = interp.interpret(program)
        print(format_result(result))
        return 0
    except LexerError as e:
        print(str(e), file=sys.stderr)
        return 1
    except ParserError as e:
        print(str(e), file=sys.stderr)
        return 1
    except RuntimeError_ as e:
        print(str(e), file=sys.stderr)
        return 1

def main(argv_=None) -> int:
    if argv_ is None:
        argv_ = sys.argv
    
    if len(argv_) == 2:
        if argv_[1] != "-h":
            path = argv_[1]
            try:
                with open(path, "r", encoding="utf-8") as f:
                    source = f.read()
            except OSError as e:
                print(f"{path}: cannot read file: {e}", file=sys.stderr)
                return 1
            return run_source(source, path)
            
        else:
            print(
"""
This is simple interpeter Pascal for solve simple calculating tasks on Pascal.
Example call:
python main.py <file name>
""")
    else:
        print("Wrong arguments. You should call tokenizer with flag -h",
              file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__": # pragma: no cover
    sys.exit(main())