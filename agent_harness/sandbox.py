"""Sandbox path resolution.

Every path the model passes in is resolved against a sandbox root and
then verified to stay inside it. This blocks naive escapes via
absolute paths and ``..`` traversal.

This is a **soft fence**, not a security boundary. For untrusted code
execution, combine with container isolation (no network, restricted
mounts, resource limits).
"""

from __future__ import annotations

from pathlib import Path

from agent_harness.errors import SandboxEscapeError


def safe_path(sandbox: Path, relative: str) -> Path:
    """Resolve ``relative`` inside ``sandbox`` and verify containment.

    Args:
        sandbox: Absolute sandbox root. Will be ``.resolve()``'d.
        relative: User-provided relative path. Must not start with ``/``.

    Returns:
        The fully resolved absolute path, guaranteed to be inside the
        sandbox.

    Raises:
        SandboxEscapeError: The path escapes the sandbox boundary,
            uses an absolute path, or points outside via symlinks.

    Example:
        >>> from pathlib import Path
        >>> import tempfile
        >>> with tempfile.TemporaryDirectory() as tmp:
        ...     sb = Path(tmp)
        ...     ok = safe_path(sb, "subdir/file.txt")
        ...     assert ok.is_relative_to(sb)
    """
    if not relative:
        raise SandboxEscapeError("Empty path")
    if relative.startswith("/"):
        raise SandboxEscapeError(f"Absolute paths not allowed: {relative}")

    sandbox = sandbox.resolve()
    candidate = (sandbox / relative).resolve()

    try:
        candidate.relative_to(sandbox)
    except ValueError as e:
        raise SandboxEscapeError(
            f"Path escapes sandbox: {relative} -> {candidate}"
        ) from e

    return candidate


def ensure_sandbox(sandbox: Path) -> Path:
    """Ensure the sandbox directory exists and return its resolved path."""
    sandbox = sandbox.resolve()
    sandbox.mkdir(parents=True, exist_ok=True)
    return sandbox
