import py_compile
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EXAMPLES = [
    "langgraph-whatsapp",
    "langgraph-slack",
    "langgraph-email",
    "openai-agents-whatsapp",
    "openai-agents-slack",
    "openai-agents-email",
    "claude-agents-whatsapp",
    "claude-agents-slack",
    "claude-agents-email",
    "crewai-whatsapp",
    "crewai-slack",
    "crewai-email",
    "custom-whatsapp",
    "custom-slack",
    "custom-email",
]


def main() -> int:
    errors: list[str] = []

    for name in EXAMPLES:
        folder = ROOT / name
        for req in ("README.md", ".env.example", "requirements.txt", "server.py"):
            if not (folder / req).is_file():
                errors.append(f"Missing {name}/{req}")

        server_py = folder / "server.py"
        if server_py.is_file():
            try:
                py_compile.compile(str(server_py), doraise=True)
            except py_compile.PyCompileError as exc:
                errors.append(f"Python syntax error in {name}/server.py: {exc}")

            # The code decides who gets the reply. A model that may choose the conversation can
            # be talked into writing to somebody else by the message it reads.
            if "conversation_id" in server_py.read_text():
                errors.append(f"{name}/server.py: the model must not choose the conversation")

        if name.startswith("custom-"):
            for req in ("package.json", "server.js"):
                if not (folder / req).is_file():
                    errors.append(f"Missing {name}/{req}")
            server_js = folder / "server.js"
            if server_js.is_file():
                res = subprocess.run(
                    ["node", "--check", str(server_js)],
                    capture_output=True,
                    text=True,
                )
                if res.returncode != 0:
                    errors.append(f"Node syntax error in {name}/server.js: {res.stderr}")

    behaviour = subprocess.run([sys.executable, str(ROOT / "scripts" / "any_channel_test.py")], capture_output=True, text=True)
    if behaviour.returncode != 0:
        errors.append(f"any-channel does not behave as expected:\n{behaviour.stderr}")

    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1

    print(f"OK: Verified {len(EXAMPLES)} example projects (Python + Node syntax & required files), and any-channel answers as expected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
