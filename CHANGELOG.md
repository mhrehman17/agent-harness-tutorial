# Changelog

All notable changes to this project are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] — 2026-05-19

Initial release. Companion code to the "Building Agent Harnesses" conference tutorial.

### Added
- Core `Agent` class with iteration limit, token budget, and structured result reporting.
- `Tool` and `ToolRegistry` primitives for declaring tools the model can call.
- Filesystem tool set: `list_files`, `read_file`, `write_file`, `edit_file`.
- Bash tool with configurable timeout, scoped to a sandbox directory.
- Sandbox path-escape protection (`safe_path`).
- Head-and-tail truncation utility for bounding tool outputs.
- Prompt caching support via the `cache_system_prompt` config flag.
- JSONL trajectory logger with companion replay script.
- `FakeClient` test fixture for testing agent loops without an API key.
- Examples: minimal agent (single tool) and coding agent (full CLI).
- Sandbox seed scenarios: `calculator_bug`, `csv_parser`.
- GitHub Actions CI for Ubuntu and macOS on Python 3.10–3.12.
- Comprehensive test suite (50+ tests, all deterministic).
- Documentation: tutorial, design notes, security notes, contributing guide.
- Conference slide deck and speaker notes.
