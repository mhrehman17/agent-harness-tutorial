# Design

A short document on the architectural choices behind this codebase. The goal is to make the tradeoffs explicit so you can decide which ones to keep when you fork it.

## Guiding principles

**Readable over clever.** This is teaching code. Every module should be readable top to bottom without jumping around. No metaclasses, no decorators that hide control flow, no clever abstractions. If a junior engineer can't trace what happens when `Agent.run()` is called, the code is wrong.

**One file per concept.** `agent.py` has the loop. `tools/filesystem.py` has the filesystem tools. `sandbox.py` has the path-escape logic. Where you look should be where the thing lives.

**No framework dependencies.** We use the Anthropic SDK because that's the API we're calling. Everything else is the standard library. Adding LangChain or similar would defeat the point of the exercise.

## The agent loop (`agent.py`)

Why a single class rather than a free function? Because configuration, the client, the registry, the logger, and the callback are all things you want to wire up once and reuse. The `Agent` class is essentially a parameter bag with one method.

Why pass the full `response.content` list back into history rather than just text? Because the API uses `tool_use_id`s to match results to calls. If you strip the assistant's `tool_use` blocks, the next request fails. Beginners trip on this; the docstring calls it out.

Why a hardcoded retry on rate limits but raise on everything else? Because rate limits are the only API error the harness can usefully recover from. Network failures are usually transient too, but the SDK retries them internally. Anything else (auth failure, malformed request, 5xx) usually indicates a bug; better to surface it.

Why `AgentResult` instead of raising on failure? Because most callers want the partial state — message history, token counts — even when something went wrong. Exceptions lose that context. Result objects with a `status` field let callers handle different failure modes differently.

## Tools (`_tool_core.py`, `tools/*.py`)

Why dataclasses instead of an ABC? Because tools don't need polymorphism. They need data (name, description, schema) and one callable (executor). A dataclass models this perfectly.

Why factory functions (`filesystem_tools(path)`) instead of classes? Because the only "state" a tool has is its sandbox configuration. Passing it as a closure is cleaner than building a class hierarchy. If a tool ever needed more state, it can graduate to a class.

Why a `parallel_safe` flag instead of running everything in parallel? Because side-effecting tools (`write_file`, `bash`) can interfere with each other when run concurrently. The default is `False` (serial) and tools opt in to parallelism. This deck doesn't actually implement parallel execution to keep the loop simple — extending the loop to honor the flag is a good exercise.

## Sandboxing (`sandbox.py`)

Why both an absolute-path check AND `relative_to`? Because they catch different things:

- Absolute path check: catches `/etc/passwd` directly.
- `relative_to` check: catches `../../../etc/passwd` after `.resolve()` normalizes it.

Symlinks pointing outside the sandbox are caught because `.resolve()` follows them. There's a test for this in `test_sandbox.py`.

The repeated warning that this is a **soft fence** is important. The sandbox stops the model from naively asking to write outside the directory, but the `bash` tool can run commands that use absolute paths, write through `/proc`, or otherwise escape. For real isolation, run the agent inside a Docker container with `--network=none` and `--read-only` plus a writable tmpfs mount for the sandbox.

## Truncation (`truncate.py`)

Head-and-tail truncation rather than head-only because errors typically appear at the bottom of output (final stack frame, last log line, summary). Truncating the middle preserves the most actionable information.

The default ratio (35% head, 65% tail) is tuned for shell output where context is at the top and verdicts are at the bottom. For pure logs you might want a higher tail ratio; for documentation pages, more head.

## Logging (`logging.py`)

Why JSONL rather than a database or a more structured format? Because JSONL is grep-able, replayable, and trivially shippable. The replay script in `scripts/replay.py` shows how easy it is to render. For production at scale, you'd want to ship these to a structured store (BigQuery, Honeycomb, Datadog) — but the same JSON shape works there too.

Why a `NullLogger` class instead of `Optional[TrajectoryLogger]` everywhere? Because checking for `None` at every log site clutters the agent code. The null object pattern keeps `self.logger.log(...)` unconditional.

## Configuration (`config.py`)

Why `@dataclass(frozen=True)` for config? Because changing config mid-run is almost always a bug. Frozen dataclasses make this an error rather than a subtle race condition.

Why an `extra: dict` field? Because future features might need flags we haven't anticipated, and we don't want every change to be a breaking API change. Tests that exercise experimental features can stash flags there.

## Testing (`tests/`)

Why a fake client rather than mocking with `unittest.mock`? Because the fake client is the simplest thing that works, and it's _readable_. A reader of `tests/conftest.py` can see the entire API surface we're stubbing. `mock.patch` chains tend to obscure intent.

Why deep-copy `messages` in `FakeMessages.create`? Because the Agent reuses the same `history` list across iterations, appending as it goes. Without deep-copying at capture time, every captured call would point at the same final list. The deep copy matches what a real HTTP serialization does at send time.

The `@pytest.mark.live` marker is a placeholder pattern. There aren't any live tests in the current code, but if you add real-API integration tests, mark them `live` and they'll be skipped in CI unless explicitly invoked. CI cost protection.

## What's intentionally missing

- **Parallel tool execution.** The `parallel_safe` flag is wired up but the loop runs tools serially. Extending it with `concurrent.futures` is a half-day exercise.
- **Streaming.** The agent uses the non-streaming API. Adding `client.messages.stream` with the same loop shape is straightforward.
- **Permission system.** No per-tool approval gates. The hooks (`on_tool_call` callback) are there; building an interactive approval UI is left as an exercise.
- **Vector memory.** No RAG, no long-term memory. Add as needed.
- **Multi-agent.** A single agent. Manager-worker patterns are layered on top.

Each of these is covered in the tutorial as a topic. None is essential to understanding the core loop, so they're omitted here to keep the codebase under 1000 lines.

## When to outgrow this code

The patterns here scale to production for many use cases. Reach for a different design when:

- **You need to share tools across many agents.** Move to MCP servers.
- **You need durable agent state.** Persist `messages` and `AgentResult` to a database between sessions.
- **You need fan-out parallelism at scale.** Use a job queue (Celery, Temporal) and have each worker run an agent.
- **You're hitting context window limits.** Add summarization (covered in `tutorial.md`).

The point of this codebase isn't to be a final destination — it's to be the floor from which you build up.
