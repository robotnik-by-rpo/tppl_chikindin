import argparse
import sys
from pathlib import Path

if __name__ == "__main__" and __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from glow.lexer import Lexer, LexerError
from glow.parser import Parser, ParserError
from glow.semantic import check_program
from glow.interpreter import Interpreter


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Интерпретатор языка Glow для управления RGB-светодиодами"
    )
    parser.add_argument(
        "source",
        help="путь к файлу программы (.glow)",
    )
    parser.add_argument(
        "--mode",
        choices=["sim", "device"],
        default="sim",
        help="режим работы: sim (трасса) или device (отправка на устройство)",
    )
    parser.add_argument(
        "--port",
        default=None,
        help="последовательный порт для режима device (например /dev/pts/13)",
    )
    args = parser.parse_args()

    path = Path(args.source)
    if not path.is_file():
        print(f"Ошибка: файл не найден: {args.source}", file=sys.stderr)
        return 1

    try:
        source = path.read_text(encoding="utf-8")
    except OSError as e:
        print(f"Ошибка: не удалось прочитать файл: {e}", file=sys.stderr)
        return 1

    try:
        lexer = Lexer(source)
        tokens = lexer.tokenize()
    except LexerError as e:
        print(str(e), file=sys.stderr)
        return 1

    try:
        parser_ = Parser(tokens)
        program = parser_.parse()
    except ParserError as e:
        print(str(e), file=sys.stderr)
        return 1

    errors = check_program(program)
    if errors:
        for msg in errors:
            print(msg, file=sys.stderr)
        return 1

    try:
        interp = Interpreter(
            program,
            mode=args.mode,
            port=args.port,
            output=sys.stdout,
        )
        interp.run()
        if args.mode == "sim":
            interp.print_trace()
    except Exception as e:
        print(f"Ошибка исполнения: {e}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
