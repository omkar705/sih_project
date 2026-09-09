"""Model artifact security, hashing, and offline filesystem management for Phase 8.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Security Invariants:
1. Hash Verification: Every model file is verified against its SHA-256 hash before loading.
2. Tamper Rejection: Any mismatch raises SecurityError and halts loading.
3. Air-Gap Guarantee: Models are loaded strictly from local disk (/app/data/models/).
   Remote downloads, HTTP fetching, or unverified deserialization are strictly prohibited.
4. Failed Artifact Cleanup: Partially written model files are cleaned up on training failure.
"""

import hashlib
import os
from pathlib import Path
from typing import Any
import joblib


class SecurityError(Exception):
    """Raised when model artifact integrity check fails or tampering is detected."""
    pass


DEFAULT_MODELS_DIR = Path("/app/data/models")
FALLBACK_MODELS_DIR = Path("data/models")


def get_models_dir() -> Path:
    """Resolve the persistent model artifact directory.

    Prefers /app/data/models if running in container, otherwise data/models locally.
    Creates directory if it does not exist.
    """
    if DEFAULT_MODELS_DIR.parent.exists():
        target = DEFAULT_MODELS_DIR
    else:
        target = FALLBACK_MODELS_DIR
    target.mkdir(parents=True, exist_ok=True)
    return target


def get_model_artifact_path(model_id: str, model_version: str) -> Path:
    """Return the deterministic filesystem path for a model artifact.

    Raises:
        SecurityError: If candidate path escapes the approved models directory or contains traversal characters.
    """
    if any(sep in model_id or sep in model_version for sep in ("/", "\\", "..")):
        raise SecurityError(
            f"Path traversal detected in model identifiers: model_id='{model_id}', "
            f"model_version='{model_version}' escapes approved models directory."
        )

    clean_id = model_id.strip().replace(" ", "_")
    clean_ver = model_version.strip().replace(" ", "_")
    filename = f"{clean_id}_{clean_ver}.joblib"
    models_dir = get_models_dir().resolve()
    candidate = (models_dir / filename).resolve()
    if not candidate.is_relative_to(models_dir):
        raise SecurityError(
            f"Path traversal detected: Candidate path '{candidate}' "
            f"escapes approved models directory '{models_dir}'."
        )
    return candidate


def compute_file_sha256(filepath: str | Path) -> str:
    """Compute the SHA-256 hash of a file on disk."""
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def save_model_artifact(model_obj: Any, model_id: str, model_version: str) -> tuple[str, str]:
    """Serialize model object to disk, verify its written hash, and return (path, hash).

    Raises:
        OSError: If writing fails.
    """
    path = get_model_artifact_path(model_id, model_version)
    try:
        joblib.dump(model_obj, path, compress=3)
        artifact_hash = compute_file_sha256(path)
        return str(path), artifact_hash
    except Exception:
        # Clean up partial artifact if dump failed
        if path.exists():
            try:
                path.unlink()
            except OSError:
                pass
        raise


def load_model_artifact(artifact_path: str | Path, expected_hash: str) -> Any:
    """Load model artifact from disk after strictly verifying its SHA-256 hash.

    Raises:
        FileNotFoundError: If the artifact does not exist.
        SecurityError: If the computed hash does not match expected_hash or path escapes models dir.
    """
    path = Path(artifact_path)
    models_dir = get_models_dir().resolve()
    if not path.exists():
        # Check if path is relative to models dir
        alt_path = get_models_dir() / path.name
        if alt_path.exists():
            path = alt_path
        else:
            raise FileNotFoundError(f"Model artifact not found at '{artifact_path}'")

    resolved_path = path.resolve()
    if not resolved_path.is_relative_to(models_dir):
        raise SecurityError(
            f"Path traversal detected: Artifact path '{resolved_path}' "
            f"escapes approved models directory '{models_dir}'."
        )

    actual_hash = compute_file_sha256(resolved_path)
    if actual_hash.lower() != expected_hash.lower():
        raise SecurityError(
            f"Model artifact integrity violation for '{resolved_path}': "
            f"expected SHA-256 '{expected_hash}', got '{actual_hash}'. "
            f"Loading rejected due to potential tampering or corruption."
        )

    return joblib.load(resolved_path)


def cleanup_failed_artifact(artifact_path: str | Path) -> None:
    """Safely remove a failed or corrupted model artifact from disk."""
    try:
        p = Path(artifact_path)
        if p.exists():
            p.unlink()
    except Exception:
        pass
