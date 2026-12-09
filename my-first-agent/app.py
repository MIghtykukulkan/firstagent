"""Compatibility launcher for the local agent CLI."""
from local_agent.agent import agent, run_agent
from local_agent.cli import main
from local_agent.config import MAX_PDF_TEXT_CHARS, MAX_STEPS, MODEL, SANDBOX, SYSTEM_PROMPT
from local_agent.tools import calculator, current_time, list_files, read_file, read_pdf, write_file

__all__ = [
    "agent",
    "run_agent",
    "main",
    "MAX_PDF_TEXT_CHARS",
    "MAX_STEPS",
    "MODEL",
    "SANDBOX",
    "SYSTEM_PROMPT",
    "calculator",
    "current_time",
    "list_files",
    "read_file",
    "read_pdf",
    "write_file",
]


if __name__ == "__main__":
    main()
