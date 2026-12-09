import ast
import datetime
import json
import operator
import os

from langchain.tools import tool
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from . import config

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("unsupported expression")


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression, such as '(12.5*4)/3'."""
    print(f"  [tool] calculator({{'expression': {expression!r}}})")
    try:
        return str(_eval(ast.parse(expression, mode="eval").body))
    except Exception as e:
        return f"error: {e}"


@tool
def current_time() -> str:
    """Get the current local date and time."""
    print("  [tool] current_time({})")
    return datetime.datetime.now().isoformat(timespec="seconds")


def _safe_path(path: str) -> str:
    sandbox_name = os.path.basename(os.path.normpath(config.SANDBOX))
    parts = [part for part in path.replace("\\", "/").split("/") if part not in ("", ".")]
    if parts and os.path.normcase(parts[0]) == os.path.normcase(sandbox_name):
        path = os.path.join(*parts[1:]) if len(parts) > 1 else "."

    full = os.path.abspath(os.path.join(config.SANDBOX, path))
    if os.path.commonpath([full, config.SANDBOX]) != config.SANDBOX:
        raise ValueError("path escapes sandbox")
    return full


@tool
def list_files(path: str = ".") -> str:
    """List files relative to the sandbox root; omit path or use '.' for the root."""
    print(f"  [tool] list_files({{'path': {path!r}}})")
    try:
        return json.dumps(sorted(os.listdir(_safe_path(path))))
    except (OSError, ValueError) as e:
        return f"error: {e}. Paths are relative to the sandbox root; use '.' to list the root."


@tool
def read_file(path: str) -> str:
    """Read a text file from the sandbox; PDF files are extracted as PDF text."""
    print(f"  [tool] read_file({{'path': {path!r}}})")
    try:
        full = _safe_path(path)
        if os.path.splitext(full)[1].lower() == ".pdf":
            return read_pdf.invoke({"path": path})
        with open(full, encoding="utf-8") as f:
            return f.read(8000)
    except (OSError, UnicodeError, ValueError) as e:
        return f"error: could not read '{path}': {e}"


@tool
def read_pdf(path: str) -> str:
    """Extract text from a PDF in the sandbox so its contents can be summarized."""
    print(f"  [tool] read_pdf({{'path': {path!r}}})")
    try:
        full = _safe_path(path)
        if not os.path.isfile(full) or not path.lower().endswith(".pdf"):
            return "error: path must name a PDF file inside the sandbox."

        reader = PdfReader(full)
        if reader.is_encrypted and not reader.decrypt(""):
            return "error: PDF is password-protected."

        text = "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
        if not text:
            return "error: PDF contains no extractable text; it may be scanned or image-only."
        if len(text) > config.MAX_PDF_TEXT_CHARS:
            text = (
                text[:config.MAX_PDF_TEXT_CHARS]
                + f"\n\n[Text truncated after {config.MAX_PDF_TEXT_CHARS} characters.]"
            )
        return text
    except (OSError, PdfReadError, ValueError) as e:
        return f"error: could not read PDF '{path}': {e}"


@tool
def write_file(path: str, content: str) -> str:
    """Write text to a sandbox file, overwriting it if it exists."""
    print(f"  [tool] write_file({{'path': {path!r}, 'content': {content!r}}})")
    try:
        full = _safe_path(path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} chars to {path}"
    except Exception as e:
        return f"error: {e}"
