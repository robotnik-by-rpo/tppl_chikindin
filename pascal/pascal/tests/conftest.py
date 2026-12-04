import io
import sys
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from main import run_source
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


EXAMPLES_DIR = ROOT / "examples"


@pytest.fixture
def run_pas():
    def _run(
        name: str | None = None,
        *,
        source: str | None = None,
        filename: str = "input.txt",
    ) -> tuple[int, str, str]:
        if name is not None:
            path = EXAMPLES_DIR / name
            text = path.read_text(encoding="utf-8")
            filename = name
        elif source is not None:
            text = source
        else:
            raise ValueError("укажите name или source")

        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = run_source(text, filename)
        return code, out.getvalue().strip(), err.getvalue().strip()

    return _run