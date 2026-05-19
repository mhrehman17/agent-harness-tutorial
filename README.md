# Agent Harness

[![CI](https://github.com/yourhandle/agent-harness-tutorial/actions/workflows/ci.yml/badge.svg)](https://github.com/yourhandle/agent-harness-tutorial/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A teaching implementation of an LLM agent harness — the companion code to the conference tutorial **"Building Agent Harnesses."**

This is not a framework. It's a readable reference: ~600 lines of well-tested Python that shows how to turn a language model into an agent that runs code, edits files, and recovers from errors. Read it top to bottom, fork it, build your own.

## What's in here

```
agent_harness/        # The package
├── agent.py          # The core loop — start here
├── config.py         # AgentConfig dataclass
├── _tool_core.py     # Tool + ToolRegistry primitives
├── tools/
│   ├── filesystem.py # list/read/write/edit file tools
│   └── bash.py       # sandboxed shell execution
├── sandbox.py        # path-escape protection
├── truncate.py       # output bounding
├── logging.py        # JSONL trajectory logger
└── errors.py         # exception hierarchy

examples/
├── minimal_agent.py  # ~30 lines, one tool
├── coding_agent.py   # full CLI: fix bugs in a sandboxed project
└── sandbox_seed/     # buggy starter projects

scripts/
├── seed_sandbox.py   # copy a starter project into the sandbox
└── replay.py         # render a JSONL trajectory log

tests/                # 50+ unit tests, no API key required
docs/                 # design notes + the full tutorial
```

## Install

```bash
git clone https://github.com/yourhandle/agent-harness-tutorial.git
cd agent-harness-tutorial
pip install -e ".[dev]"
```

You'll need Python 3.10+ and an Anthropic API key for the examples:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

## Quick start

A trivial agent with one tool:

```python
from agent_harness import Agent, AgentConfig, Tool
import datetime

time_tool = Tool(
    name="current_time",
    description="Returns the current date and time.",
    input_schema={"type": "object", "properties": {}},
    executor=lambda inp: (datetime.datetime.now().isoformat(), False),
)

agent = Agent(
    config=AgentConfig(system_prompt="You are concise."),
    tools=[time_tool],
)

result = agent.run("What time is it?")
print(result.final_text)
```

Or the canonical example — a coding agent that fixes bugs:

```bash
# Set up a sandbox with a known-buggy file
python scripts/seed_sandbox.py --scenario calculator

# Run the agent
python examples/coding_agent.py "Fix the failing tests in test_calculator.py"
```

You'll see it read the test, run it, see the failure, edit the source, verify, and report.

## What the agent loop looks like

The whole thing is about 100 lines in `agent_harness/agent.py`. The shape:

```python
for iteration in range(max_iterations):
    response = client.messages.create(model=..., tools=..., messages=history)
    history.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "end_turn":
        return result.with_final_text(response)

    if response.stop_reason == "tool_use":
        tool_results = [execute(b) for b in response.content if b.type == "tool_use"]
        history.append({"role": "user", "content": tool_results})
        continue
```

Everything else — sandboxing, error handling, logging, token tracking, caching — is layered on top of this skeleton.

## Tests

```bash
pytest                  # ~50 tests, runs in ~2 seconds, no API key needed
pytest --cov            # with coverage report
pytest -m live          # the few tests that call the real API
```

Tests use a `FakeClient` in `tests/conftest.py` that scripts model responses. You can study it for ideas on how to test your own agents without burning API budget.

## Design choices

A few decisions worth flagging:

**No framework.** This codebase deliberately avoids LangChain, LlamaIndex, etc. The point is to understand what's actually going on. If you want a framework, this is not it; if you want to know what a framework is doing under the hood, this is.

**Tool factories, not classes.** Tools are produced by functions (`filesystem_tools(path)`, `bash_tool(path)`) rather than subclassed. Less ceremony, easier to test.

**Soft sandbox, not strong containment.** Path-escape checks prevent naive escapes. They do **not** prevent a determined adversary or a compromised model. For untrusted code execution, run the whole thing in a container with no network access. See `docs/security.md`.

**Prompt caching on by default.** System prompts are cached unless you opt out. For multi-turn agents, this is roughly a 2x cost reduction.

**JSONL trajectory logs.** Every session writes a structured log you can `grep`, replay, or use as test fixtures.

For more context on the design choices, see `docs/design.md`.

## The tutorial

The conference tutorial this code accompanies is in `docs/tutorial.md` — a long-form walkthrough of every concept covered here, with full code, diagrams, and production considerations. About a 60-minute read.

The conference slides are in `docs/slides.pptx` and speaker notes in `docs/speaker_notes.md`.

## Contributing

Bug reports and PRs welcome. The codebase is intentionally small; please don't add dependencies without strong justification.

Before submitting:

```bash
ruff check .
mypy agent_harness
pytest
```

## License

MIT — see [LICENSE](LICENSE).
