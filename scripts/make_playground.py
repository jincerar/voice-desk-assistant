import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

FOLDER = Path.home() / "assistant-playground"

FILES = {
    "README.md": "# Playground\n\nA throwaway project for testing the assistant. Run the tests with `python -m unittest`.\n",
    "textkit.py": (
        "def shout(text):\n"
        "    return text.upper() + \"!\"\n"
        "\n"
        "\n"
        "def count_words(text):\n"
        "    return len(text.split(\" \"))\n"
    ),
    "slow.py": "import time\n\ntime.sleep(100)\nprint(\"done waiting\")\n",
    "test_textkit.py": (
        "import unittest\n"
        "\n"
        "import textkit\n"
        "\n"
        "\n"
        "class TextkitTest(unittest.TestCase):\n"
        "    def test_shout(self):\n"
        "        self.assertEqual(textkit.shout(\"hi\"), \"HI!\")\n"
        "\n"
        "    def test_count_words_with_two_spaces(self):\n"
        "        self.assertEqual(textkit.count_words(\"two  spaces\"), 2)\n"
        "\n"
        "\n"
        "if __name__ == \"__main__\":\n"
        "    unittest.main()\n"
    ),
}


def _writable(function, path, _):
    os.chmod(path, stat.S_IWRITE)
    function(path)


def main():
    if FOLDER.exists():
        # Only a playground this script made is replaced.
        if not (FOLDER / "slow.py").exists():
            sys.exit(f"{FOLDER} exists and is not a playground; move it away first.")
        shutil.rmtree(FOLDER, onerror=_writable)
    FOLDER.mkdir()
    for name, content in FILES.items():
        (FOLDER / name).write_text(content, encoding="utf-8")
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "Start of the playground"]):
        subprocess.run(["git", "-C", str(FOLDER), *args], check=True)
    print(FOLDER)


if __name__ == "__main__":
    main()
