"""Serve a local browser UI for the LangChain agent."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .agent import run_agent
from .config import MODEL, SANDBOX

HOST = "127.0.0.1"
PORT = int(os.environ.get("AGENT_UI_PORT", "8080"))
MAX_REQUEST_BYTES = 16 * 1024
MAX_MESSAGE_CHARS = 8000
INDEX_HTML = (Path(__file__).parent / "templates" / "index.html").read_bytes()

_conversation = []
_conversation_lock = threading.Lock()


def _message_text(message) -> str:
    content = message.content
    return content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)


def _visible_history():
    history = []
    for message in _conversation:
        message_type = getattr(message, "type", None)
        if message_type == "human":
            history.append({"role": "user", "content": _message_text(message)})
        elif message_type == "ai" and not getattr(message, "tool_calls", []):
            history.append({"role": "assistant", "content": _message_text(message)})
    return history


class AgentRequestHandler(BaseHTTPRequestHandler):
    server_version = "LocalAgentUI/1.0"

    def _send_bytes(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def _check_local_request(self) -> bool:
        port = self.server.server_port
        allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        host = self.headers.get("Host", "").lower()
        if host not in allowed_hosts:
            self._send_json(403, {"error": "Only local browser requests are allowed."})
            return False

        origin = self.headers.get("Origin")
        allowed_origins = {f"http://{allowed_host}" for allowed_host in allowed_hosts}
        if origin and origin not in allowed_origins:
            self._send_json(403, {"error": "Cross-origin requests are not allowed."})
            return False
        return True

    def do_GET(self) -> None:
        if not self._check_local_request():
            return

        path = urlsplit(self.path).path
        if path == "/":
            self._send_bytes(200, "text/html; charset=utf-8", INDEX_HTML)
        elif path == "/api/history":
            with _conversation_lock:
                self._send_json(200, {"messages": _visible_history()})
        elif path == "/favicon.ico":
            self._send_bytes(204, "image/x-icon", b"")
        else:
            self._send_json(404, {"error": "Not found."})

    def do_POST(self) -> None:
        if not self._check_local_request():
            return

        path = urlsplit(self.path).path
        if path == "/api/reset":
            with _conversation_lock:
                _conversation.clear()
            self._send_json(200, {"ok": True})
            return
        if path != "/api/chat":
            self._send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "Content-Type must be application/json."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._send_json(400, {"error": "A valid Content-Length header is required."})
            return
        if content_length <= 0:
            self._send_json(400, {"error": "A JSON request body is required."})
            return
        if content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Request body is too large."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "Request body must be valid UTF-8 JSON."})
            return
        if not isinstance(payload, dict) or not isinstance(payload.get("message"), str):
            self._send_json(400, {"error": "The request must include a string 'message'."})
            return

        message = payload["message"].strip()
        if not message:
            self._send_json(400, {"error": "Message cannot be empty."})
            return
        if len(message) > MAX_MESSAGE_CHARS:
            self._send_json(413, {"error": "Message is too long."})
            return

        with _conversation_lock:
            previous_length = len(_conversation)
            _conversation.append({"role": "user", "content": message})
            succeeded = False
            try:
                reply = run_agent(_conversation)
                succeeded = True
            finally:
                if not succeeded:
                    del _conversation[previous_length:]

        self._send_json(200, {"reply": reply})


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), AgentRequestHandler)
    print(
        f"Local agent UI using {MODEL}. Sandbox: {SANDBOX}\n"
        f"Open http://127.0.0.1:{PORT} in your browser. Press Ctrl+C to stop."
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping local agent UI.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
