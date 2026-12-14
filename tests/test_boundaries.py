from pathlib import Path

FORBIDDEN = ("flask", "adapters", "json", "csv", "requests", "tkinter")


def test_core_does_not_import_adapters():
    core_path = Path(__file__).resolve().parent.parent / "core.py"
    source = core_path.read_text(encoding="utf-8")

    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith(("import ", "from ")):
            module = stripped.split()[1].split(".")[0]
            assert module not in FORBIDDEN, f"Заборонений імпорт у ядрі: {stripped}"