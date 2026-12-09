from .agent import run_agent
from .config import MODEL, SANDBOX


def main() -> None:
    print(f"Local agent running on {MODEL}. Sandbox: {SANDBOX}. Ctrl+C or 'exit' to quit.\n")
    messages = []
    while True:
        try:
            user = input("you> ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if user.lower() in {"exit", "quit"}:
            break
        if not user:
            continue
        messages.append({"role": "user", "content": user})
        print("<agent>", run_agent(messages), "\n")
