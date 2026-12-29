"""Проверка опубликованной сборки и решений в отдельном временном каталоге."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[1]
app = Path(sys.argv[1]) if len(sys.argv)>1 else root / "DevOps.pyz"
app = app.resolve()
sys.path.insert(0, str(app))


async def ui(c):
    from course_ui import Course
    screen = Course(c.validate({"done": [], "notes": {}}))
    async with screen.run_test(size=(100, 30)) as pilot:
        await pilot.press("enter", "enter", "l")
        await pilot.pause()
        assert screen.mode == "lab"
        for cmd in ["pwd", "ls", "head -n 2 events.txt"]:
            screen.ui_cmd.value = cmd
            await pilot.press("enter")
            for _ in range(100):
                await pilot.pause(.05)
                if not screen.busy:
                    break
        assert 0 in screen.s["labs"]
        await pilot.press("escape", "right", "enter")
        assert screen.mode == "python"
        await pilot.press("escape", "escape", "f4")
        assert screen.mode == "quiz"
        for _ in range(10):
            await pilot.press(str(screen.order.index(1)+1), "enter")
        assert screen.s["best"] == 10
        await pilot.press("f10")


with tempfile.TemporaryDirectory() as folder:
    os.environ["DEVOPS_HOME"] = folder
    import course_core as c
    with zipfile.ZipFile(app) as z:
        assert z.testzip() is None
        for path in (root / "src").glob("*.py"):
            assert z.read(path.name).decode().splitlines() == path.read_text(encoding="utf-8").splitlines(), path.name
    c.setup()
    assert len(c.W) == len(c.LABS) == 24
    for i, stages in enumerate(c.LABS):
        directory = c.labdir(i)
        for goal, cmd, expected in stages:
            rc, output = c.shell_cmd(directory, cmd)
            assert c.check_lab(directory, expected, rc, output), (i+1, goal, rc, output)
        c.save(c.solution(i), c.W[i]["task"]["sol"])
        ok, report = c.judge(i)
        assert ok, (i+1, report)
    print("Bash:", sum(map(len, c.LABS)), "Python:", sum(len(w["task"]["tests"]) for w in c.W))
    asyncio.run(ui(c))
    print("Интерфейс и тест на время работают")

