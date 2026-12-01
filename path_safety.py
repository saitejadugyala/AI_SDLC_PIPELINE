"""Validation for repository-relative file paths produced by agents.

Generated paths come from an LLM, and the LLM's prompt contains untrusted
repository content, so a path is treated as untrusted input. The same rules
are enforced again inside the MCP server (the last boundary before GitHub).

This module additionally enforces AML (Anti-Money Laundering) RAG data processing
specific path and input safety checks to mitigate security and operational risks.
"""

from pathlib import PurePosixPath
import re

MAX_PATH_LEN = 512

# Writing here would let generated code change CI or leak through it, or
# corrupt repository internals. Nothing in the pipeline legitimately needs them.
DENIED_PREFIXES = (".git/", ".github/workflows/")
DENIED_FILENAMES = {".env", ".git", ".gitmodules"}

# AML RAG specific denied patterns to further restrict potentially unsafe paths
AML_DENIED_PREFIXES = ("aml_data/secret/", "aml_data/private/")
AML_DENIED_FILENAMES = {"aml_secrets.json", "aml_keys.txt"}

class UnsafePathError(ValueError):
    pass


def validate_repo_path(path: str) -> str:
    """Returns the normalized POSIX path, or raises UnsafePathError."""
    if not isinstance(path, str) or not path.strip():
        raise UnsafePathError("empty path")
    if len(path) > MAX_PATH_LEN:
        raise UnsafePathError("path too long")
    if "\x00" in path or "\\" in path:
        raise UnsafePathError(f"illegal character in path: {path!r}")
    if path.startswith("/") or (len(path) > 1 and path[1] == ":"):
        raise UnsafePathError(f"absolute path not allowed: {path!r}")

    parts = [p for p in PurePosixPath(path).parts if p not in ("", ".")]
    if not parts:
        raise UnsafePathError(f"empty path: {path!r}")
    if any(p == ".." for p in parts):
        raise UnsafePathError(f"parent-directory segment not allowed: {path!r}")
    normalized = "/".join(parts)

    lower = normalized.lower()
    if any(lower.startswith(prefix) for prefix in DENIED_PREFIXES) or "/.git/" in f"/{lower}":
        raise UnsafePathError(f"writing to {normalized!r} is not allowed")
    name = parts[-1].lower()
    if name in DENIED_FILENAMES or (name.startswith(".env.") and name != ".env.example"):
        raise UnsafePathError(f"writing secret/config file {normalized!r} is not allowed")

    return normalized


def sanitize_aml_file_paths(path: str) -> str:
    """Sanitize AML RAG specific file paths to ensure secure directory and filename usage.

    Raises UnsafePathError if the path violates AML-specific path restrictions.
    """
    normalized = validate_repo_path(path)

    lower = normalized.lower()
    if any(lower.startswith(prefix) for prefix in AML_DENIED_PREFIXES):
        raise UnsafePathError(f"AML-protected path prefix not allowed: {normalized!r}")
    if lower in AML_DENIED_FILENAMES:
        raise UnsafePathError(f"AML protected filename not allowed: {normalized!r}")

    # AML paths should be under 'aml_data/' directory
    if not lower.startswith("aml_data/"):
        raise UnsafePathError(f"AML data path must be under 'aml_data/': {normalized!r}")

    return normalized


def validate_aml_input_safety(input_str: str) -> None:
    """Validate AML RAG input strings to mitigate security risks.

    Raises UnsafePathError if input contains unsafe patterns.
    """
    if not isinstance(input_str, str) or not input_str.strip():
        raise UnsafePathError("empty AML input string")

    # Limit input length
    MAX_INPUT_LEN = 2048
    if len(input_str) > MAX_INPUT_LEN:
        raise UnsafePathError("AML input string too long")

    # Disallow null bytes or control characters (except whitespace)
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", input_str):
        raise UnsafePathError("AML input contains illegal control characters")

    # Disallow potential injection patterns (basic heuristic)
    dangerous_patterns = [
        r"\bimport\b",
        r"\beval\b",
        r"\bexec\b",
        r"\bopen\b",
        r"\b__.*__\b",
        r";",
        r"&",
        r"\|",
        r"\$",
        r"<",
        r">",
    ]
    for pattern in dangerous_patterns:
        if re.search(pattern, input_str, re.IGNORECASE):
            raise UnsafePathError(f"AML input contains dangerous pattern: {pattern}")

    # Could add further domain specific validation here

    # Input seems safe
    return
