"""TEST-M01, TEST-M02, TEST-M04, TEST-M05, TEST-M31: Feature matrix construction tests.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform
"""

import uuid
import numpy as np
from app.ml.matrix import FeatureMatrixBuilder
from app.ml.models import MLEntityScope
from tests.ml.conftest import generate_mock_feature_record


def test_deterministic_feature_matrix_construction():
    """TEST-M01: Verify that identical records yield byte-for-byte identical matrix and hash."""
    f_run = uuid.uuid4()
    r1 = generate_mock_feature_record(MLEntityScope.ADDRESS, "addr_1", f_run)
    r2 = generate_mock_feature_record(MLEntityScope.ADDRESS, "addr_2", f_run)

    m1 = FeatureMatrixBuilder.build_matrix([r1, r2], MLEntityScope.ADDRESS)
    m2 = FeatureMatrixBuilder.build_matrix([r2, r1], MLEntityScope.ADDRESS)  # Reversed input order

    assert m1.matrix_hash == m2.matrix_hash
    assert m1.entity_ids == ["addr_1", "addr_2"]
    assert m2.entity_ids == ["addr_1", "addr_2"]
    np.testing.assert_array_equal(m1.matrix, m2.matrix)


def test_deterministic_feature_ordering_alphabetical():
    """TEST-M02: Verify that feature column ordering is strictly alphabetical."""
    ip_names = FeatureMatrixBuilder.get_ordered_feature_names(MLEntityScope.IP)
    tx_names = FeatureMatrixBuilder.get_ordered_feature_names(MLEntityScope.TRANSACTION)
    addr_names = FeatureMatrixBuilder.get_ordered_feature_names(MLEntityScope.ADDRESS)

    assert ip_names == sorted(ip_names)
    assert len(ip_names) == 16
    assert tx_names == sorted(tx_names)
    assert len(tx_names) == 15
    assert addr_names == sorted(addr_names)
    assert len(addr_names) == 16


def test_entity_type_separation():
    """TEST-M05: Verify that records belonging to other entity types are filtered out."""
    f_run = uuid.uuid4()
    r_ip = generate_mock_feature_record(MLEntityScope.IP, "192.168.1.1", f_run)
    r_addr = generate_mock_feature_record(MLEntityScope.ADDRESS, "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa", f_run)

    m_addr = FeatureMatrixBuilder.build_matrix([r_ip, r_addr], MLEntityScope.ADDRESS)
    assert len(m_addr.entity_ids) == 1
    assert m_addr.entity_ids[0] == "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa"


def test_missing_values_and_sparse_features():
    """TEST-M04, TEST-M31: Verify that None/null values in records yield np.nan in matrix."""
    f_run = uuid.uuid4()
    r = generate_mock_feature_record(
        MLEntityScope.ADDRESS,
        "addr_sparse",
        f_run,
        values_override={"inter_tx_interval_mean": None, "inter_tx_interval_std": None},
    )
    m = FeatureMatrixBuilder.build_matrix([r], MLEntityScope.ADDRESS)
    col_idx_mean = m.feature_names.index("inter_tx_interval_mean")
    col_idx_std = m.feature_names.index("inter_tx_interval_std")

    assert np.isnan(m.matrix[0, col_idx_mean])
    assert np.isnan(m.matrix[0, col_idx_std])
