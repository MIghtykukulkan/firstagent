# Local Agent

A local LangChain agent backed by Ollama. The code is organized as the
`local_agent` Python package; `app.py` and `web_ui.py` remain as compatibility
launchers.

## Setup

From this directory, install the dependencies and make sure Ollama is running
with the configured model:

```powershell
python -m pip install -r requirements.txt
ollama pull llama3.1:latest
```

Run the command-line interface:

```powershell
python -m local_agent
```

Run the browser interface on `http://127.0.0.1:8080`:

```powershell
python -m local_agent.web_ui
```

The previous launch commands also work:

```powershell
python app.py
python web_ui.py
```

## Project layout

- `local_agent/config.py`: model, sandbox, and agent settings
- `local_agent/tools.py`: calculator, clock, file, and PDF tools
- `local_agent/agent.py`: LangChain agent and invocation
- `local_agent/cli.py`: terminal interface
- `local_agent/web_ui.py`: local HTTP server
- `local_agent/templates/index.html`: browser interface
- `sandbox/`: files available to the agent

Set `AGENT_MODEL` to change the Ollama model, `AGENT_WORKDIR` to choose a
sandbox directory, or `AGENT_UI_PORT` to change the browser UI port.
