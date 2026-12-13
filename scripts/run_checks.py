import argparse
import os
import re
import subprocess
import sys
from pathlib import Path


def checks():
    python = sys.executable
    bin_dir = Path(python).parent
    pyrefly = bin_dir / ("pyrefly.exe" if os.name == "nt" else "pyrefly")
    vulture_args = ["vulture", "src"]
    if Path("vulture_whitelist.py").is_file():
        vulture_args.append("vulture_whitelist.py")
    return [
        ("Black", ["black", "--check", "--diff", "--workers", "1", "src"], [python, "-m"]),
        ("Flake8", ["flake8", "--extend-ignore=CCR001", "src"], [python, "-m"]),
        (
            "Cognitive Complexity",
            ["flake8", "--max-cognitive-complexity=7", "--select=CCR001", "src"],
            [python, "-m"],
        ),
        ("Pyrefly", ["pyrefly", "check", "--config", "pyrefly.toml"], [str(pyrefly)]),
        ("Vulture", vulture_args, [python, "-m"]),
        ("Bandit", ["bandit", "-r", "src"], [python, "-m"]),
        ("Pytest", ["pytest", "-q"], [python, "-m"]),
    ]


def main():
    parser = argparse.ArgumentParser(
        description="Run static analysis and pytest in order."
    )
    parser.add_argument(
        "--report", type=Path, default=Path("static-analysis-report.md")
    )
    parser.add_argument(
        "--all-results",
        action="store_true",
        help="Continue after failures to collect a baseline.",
    )
    options = parser.parse_args()
    options.report.write_text("# Фактический отчёт о проверках\n", encoding="utf-8")
    exit_code = 0
    for title, args, prefix in checks():
        command = prefix if title == "Pyrefly" else [*prefix, args[0]]
        command = [*command, *args[1:]]
        print(f"\n[{title}] {' '.join(args)}", flush=True)
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
            check=False,
            env={**os.environ, "NO_COLOR": "1", "PYTHONIOENCODING": "utf-8"},
        )
        output = result.stdout.rstrip() or "(пустой вывод)"
        print(output, flush=True)
        longest = max((len(run) for run in re.findall(r"\x60+", output)), default=0)
        fence = "\x60" * max(3, longest + 1)
        with options.report.open("a", encoding="utf-8") as report:
            report.write(
                f"\n## {title}\n\nКоманда: \x60{' '.join(args)}\x60"
                f"\n\nКод завершения: **{result.returncode}**\n\n"
                f"{fence}text\n{output}\n{fence}\n"
            )
        if result.returncode:
            exit_code = exit_code or result.returncode
            if not options.all_results:
                break
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
