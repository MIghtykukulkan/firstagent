import os


MODEL = os.environ.get("AGENT_MODEL", "llama3.1:latest")
MAX_STEPS = 6
MAX_PDF_TEXT_CHARS = 20000

PROJECT_DIRECTORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _default_sandbox() -> str:
    candidates = (
        os.path.join(PROJECT_DIRECTORY, "sandbox"),
        os.path.join(PROJECT_DIRECTORY, "..", "sandbox"),
    )
    for candidate in candidates:
        if os.path.isdir(candidate) and os.listdir(candidate):
            return candidate
    return candidates[0]


SANDBOX = os.path.abspath(os.environ.get("AGENT_WORKDIR", _default_sandbox()))
os.makedirs(SANDBOX, exist_ok=True)

SYSTEM_PROMPT = (
    "You are a helpful local assistant with access to tools. "
    "Use a tool whenever it gives a more reliable answer than guessing "
    "(math, time, files). After getting tool results, answer concisely. "
    "The configured sandbox is the root for file tools: omit the path or use '.' "
    "to list that root, and use paths like 'resume.pdf' rather than prefixing "
    "them with 'sandbox/'. When asked to summarize a PDF, use read_pdf first "
    "and mention if its extracted text was truncated. Do not claim a permission "
    "problem unless a file tool explicitly reports access denied."
)
