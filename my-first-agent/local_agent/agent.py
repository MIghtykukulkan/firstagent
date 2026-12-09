from langchain.agents import create_agent
from langchain_ollama import ChatOllama
from langgraph.errors import GraphRecursionError

from .config import MAX_STEPS, MODEL, SYSTEM_PROMPT
from .tools import calculator, current_time, list_files, read_file, read_pdf, write_file

agent = create_agent(
    model=ChatOllama(model=MODEL),
    tools=[calculator, current_time, list_files, read_file, read_pdf, write_file],
    system_prompt=SYSTEM_PROMPT,
)


def run_agent(messages: list) -> str:
    try:
        result = agent.invoke(
            {"messages": messages},
            # Each tool round uses model and tool steps, then needs one final model step.
            config={"recursion_limit": 2 * MAX_STEPS + 1},
        )
    except GraphRecursionError:
        return "Stopped: reached max steps without a final answer."

    messages[:] = result["messages"]
    return result["messages"][-1].content
