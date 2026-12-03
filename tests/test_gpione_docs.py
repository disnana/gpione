"""Documentation code blocks must be valid Python; blocks marked run are executed."""
import re
import unittest
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs" / "ja"
BLOCK = re.compile(r"(<!-- run -->\s*)?```python\n(.*?)```", re.S)


def blocks():
    for path in sorted(DOCS.glob("*.md")):
        for match in BLOCK.finditer(path.read_text(encoding="utf-8")):
            yield path.name, bool(match.group(1)), match.group(2)


class DocsCodeTests(unittest.TestCase):
    def test_all_python_blocks_compile(self):
        count = 0
        for name, _, code in blocks():
            with self.subTest(doc=name, code=code[:40]):
                compile(code, name, "exec")
            count += 1
        self.assertGreater(count, 5)

    def test_marked_blocks_run(self):
        ran = 0
        for name, run, code in blocks():
            if not run:
                continue
            with self.subTest(doc=name, code=code[:40]):
                exec(compile(code, name, "exec"), {"__name__": "__doc__"})
            ran += 1
        self.assertGreaterEqual(ran, 3)
