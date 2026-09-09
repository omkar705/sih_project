"""TEST-M08, TEST-M09, TEST-M26: Model artifact security and tamper rejection tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import socket
import pytest
from app.ml.security import (
    SecurityError,
    load_model_artifact,
    save_model_artifact,
)


def test_model_artifact_tamper_rejection(tmp_path):
    """TEST-M09: Verify that modified artifact bytes trigger SecurityError."""
    dummy_payload = {"key": "test_value"}
    path_str, artifact_hash = save_model_artifact(dummy_payload, "tamper_test", "1.0.0")

    # Tamper with file
    with open(path_str, "ab") as f:
        f.write(b"corrupted_byte")

    with pytest.raises(SecurityError, match="Model artifact integrity violation"):
        load_model_artifact(path_str, artifact_hash)


def test_strict_offline_execution():
    """TEST-M26: Verify that operational ML functions do not attempt network connections."""
    def guarded_socket(*args, **kwargs):
        raise RuntimeError("Network call attempted during strict offline ML test!")

    orig_socket = socket.socket
    socket.socket = guarded_socket
    try:
        from app.ml.canonical import canonical_json_dump
        assert canonical_json_dump({"test": 1}) == '{"test":1}'
    finally:
        socket.socket = orig_socket


def test_model_id_and_version_input_validation():
    """Verify strict validation for model_id and model_version in requests."""
    import uuid
    from pydantic import ValidationError
    from app.ml.models import MLEntityScope
    from app.ml.schemas import MLInferenceRequest, MLTrainingRequest

    # 1. Valid inputs must succeed
    valid_ids = ["model_01", "bitcoin-iforest", "isoforest_v1", "test123_456"]
    valid_versions = ["1.0.0", "1.1.0", "2.0.0", "v1.0.0"]

    for vid in valid_ids:
        for vver in valid_versions:
            req = MLTrainingRequest(
                model_id=vid,
                entity_scope=MLEntityScope.IP,
                model_version=vver,
            )
            assert req.model_id == vid
            assert req.model_version == vver

            inf_req = MLInferenceRequest(
                model_id=vid,
                model_version=vver,
                feature_run_id=uuid.uuid4(),
            )
            assert inf_req.model_id == vid
            assert inf_req.model_version == vver

    # 2. Invalid model_id must fail validation
    invalid_ids = [
        "../model",
        r"..\model",
        "model/name",
        "model name",
        "model.exe",
        "/path/model",
        "model;drop",
    ]
    for inv_id in invalid_ids:
        with pytest.raises(ValidationError):
            MLTrainingRequest(
                model_id=inv_id,
                entity_scope=MLEntityScope.IP,
            )
        with pytest.raises(ValidationError):
            MLInferenceRequest(
                model_id=inv_id,
                feature_run_id=uuid.uuid4(),
            )

    # 3. Invalid model_version must fail validation
    invalid_versions = [
        "../1.0.0",
        r"..\1.0.0",
        "1.0.0/..",
        "1..0",
        "1.0.0 exe",
        ".1.0",
        "1.0.",
    ]
    for inv_ver in invalid_versions:
        with pytest.raises(ValidationError):
            MLTrainingRequest(
                model_id="valid_model",
                entity_scope=MLEntityScope.IP,
                model_version=inv_ver,
            )
        with pytest.raises(ValidationError):
            MLInferenceRequest(
                model_id="valid_model",
                model_version=inv_ver,
                feature_run_id=uuid.uuid4(),
            )


def test_artifact_path_containment_and_escape_rejection(tmp_path):
    """Verify that path traversal attempts escaping the approved models directory are rejected."""
    from app.ml.security import get_model_artifact_path, get_models_dir

    models_dir = get_models_dir()

    # Legitimate model path must remain inside models_dir
    legit_path = get_model_artifact_path("valid_model_id", "1.0.0")
    assert legit_path.resolve().is_relative_to(models_dir.resolve())

    # Traversal model_id escaping directory must raise SecurityError
    with pytest.raises(SecurityError, match="escapes approved models directory"):
        get_model_artifact_path("../../evil_model", "1.0.0")

    with pytest.raises(SecurityError, match="escapes approved models directory"):
        get_model_artifact_path("evil_model", "../../1.0.0")

    # load_model_artifact with file outside models_dir must raise SecurityError
    outside_file = tmp_path / "outside_model.joblib"
    outside_file.write_bytes(b"dummy")
    with pytest.raises(SecurityError, match="escapes approved models directory"):
        load_model_artifact(outside_file, "dummyhash")

