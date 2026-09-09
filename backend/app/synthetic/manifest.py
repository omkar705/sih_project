"""Dataset manifest generation and cryptographic audit logging."""

import hashlib
import json
import os
from typing import Any, Dict

from app.synthetic.schemas import DatasetManifest

SCIENTIFIC_DISCLAIMER = (
    "DISCLAIMER: This dataset contains purely synthetic transactions and network observations "
    "generated for algorithmic benchmarking and validation of the SIH 26146 platform. "
    "Suspicious-like behavioral scenarios demonstrate the platform's ability to model and detect "
    "deliberately injected structural patterns. They do NOT represent real-world criminal activity, "
    "legal culpability, or real individuals. IP addresses reflect simulated network observation points, "
    "not personal identities or immutable transaction originators. Bitcoin addresses do not identify individuals."
)


def compute_file_sha256(file_path: str) -> str:
    """Compute SHA-256 hash of a file for cryptographic reproducibility."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


def create_and_save_manifest(
    manifest_path: str,
    dataset_version: str,
    generator_version: str,
    seed: int,
    generation_timestamp: str,
    time_window_start: str,
    time_window_end: str,
    scenario_counts: Dict[str, int],
    entity_counts: Dict[str, int],
    record_counts: Dict[str, int],
    output_files: Dict[str, str],
    validation_status: Dict[str, Any],
) -> DatasetManifest:
    """Compile dataset manifest and write JSON to disk."""
    file_hashes = {}
    for label, path in output_files.items():
        if os.path.exists(path):
            file_hashes[label] = compute_file_sha256(path)

    manifest = DatasetManifest(
        manifest_version="1.0.0",
        dataset_version=dataset_version,
        generator_version=generator_version,
        seed=seed,
        generation_timestamp=generation_timestamp,
        time_window_start=time_window_start,
        time_window_end=time_window_end,
        scenario_counts=scenario_counts,
        entity_counts=entity_counts,
        record_counts=record_counts,
        file_hashes=file_hashes,
        validation_status={k: str(v) for k, v in validation_status.items()},
        scientific_disclaimer=SCIENTIFIC_DISCLAIMER,
    )

    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest.model_dump(), f, indent=2)

    return manifest
