# Contributing

Thanks for your interest. A few notes before you open a PR.

## Scope

This is **teaching code**, not a framework. The bar for new features is high. Before adding anything, ask:

- Does this make the codebase easier to read and understand?
- Or does it add a feature that the tutorial explicitly says is left as an exercise?

If neither, it probably belongs in your own fork.

What's _always_ welcome:

- Clearer documentation
- More or better tests
- Bug fixes
- Performance improvements that don't add complexity
- Better error messages
- Compatibility fixes for new Python / SDK versions

## Setup

```bash
git clone https://github.com/yourhandle/agent-harness-tutorial.git
cd agent-harness-tutorial
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Workflow

1. Fork and clone.
2. Make a feature branch.
3. Write tests first when possible.
4. Run the full quality gate:

   ```bash
   ruff check .
   ruff format --check .
   mypy agent_harness
   pytest --cov
   ```

5. Commit with a clear message. Reference any issue.
6. Open a PR with a description of the change and why.

## Code style

- Black-compatible formatting (ruff handles this).
- Public functions and classes need docstrings.
- Type annotations on all public APIs. Internal helpers can be untyped if it improves clarity.
- Prefer composition over inheritance.
- Prefer functions over classes when there's no shared state.

## Tests

- Every bug fix should come with a regression test.
- New features need both happy-path and error-path tests.
- Tests should be fast and deterministic. No real API calls except behind `@pytest.mark.live`.
- Test names describe behavior, not implementation: `test_agent_completes_without_tools`, not `test_agent_create`.

## Don't

- Add framework dependencies (LangChain, LlamaIndex, etc.).
- Add abstraction layers without a concrete use case.
- Replace clarity with cleverness.
- Add features without documenting them.

## Questions

Open a discussion thread before opening a PR for non-trivial changes. Saves everyone time if the change isn't a good fit.
