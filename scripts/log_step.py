import argparse
import os
import re
import shlex
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", type=Path)
    parser.add_argument("title")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if not command:
        parser.error("Provide a command after the step title")

    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        output, status = result.stdout, result.returncode
    except OSError as error:
        output, status = f"{error}\n", 127
    print(output, end="")

    ticks = max((len(run) for run in re.findall(r"`+", output)), default=0)
    fence = "`" * max(3, ticks + 1)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("a", encoding="utf-8") as report:
        if report.tell() == 0:
            report.write("# Результаты проверок HW6\n\n")
            if commit := os.getenv("GITHUB_SHA"):
                report.write(f"Коммит `{commit}`\n\n")
        report.write(f"## {args.title}\n\n")
        report.write(f"Команда `{shlex.join(command)}`\n\n")
        report.write(f"Код завершения `{status}`\n\n")
        report.write(f"{fence}text\n{output.rstrip()}\n{fence}\n\n")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
