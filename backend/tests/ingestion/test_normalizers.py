"""Tests for individual data normalizers.

SIH 26146 — NTRO
"""

import pytest
from app.ingestion.normalizers.bitcoin import (
    normalize_address_list,
    normalize_amount_list,
    normalize_script_type,
    normalize_txid,
)
from app.ingestion.normalizers.geo import normalize_asn, normalize_country_code
from app.ingestion.normalizers.ip import normalize_ip
from app.ingestion.normalizers.numeric import btc_to_satoshis, normalize_port, satoshis_to_btc
from app.ingestion.normalizers.timestamp import normalize_timestamp


def test_ip_normalizer():
    assert normalize_ip("192.168.001.001") == "192.168.1.1"
    assert normalize_ip("2001:0db8:0000:0000:0000:ff00:0042:8329") == "2001:db8::ff00:42:8329"

    with pytest.raises(ValueError):
        normalize_ip("999.999.999.999")
    with pytest.raises(ValueError):
        normalize_ip("")


def test_timestamp_normalizer():
    _, s1 = normalize_timestamp("2026-03-01T12:00:00Z")
    assert s1.startswith("2026-03-01T12:00:00")

    # Unix epoch seconds (1772325802 -> 2026-03-01)
    _, s2 = normalize_timestamp("1772325802")
    assert "2026" in s2

    # Unix epoch milliseconds
    _, s3 = normalize_timestamp("1772325802000")
    assert "2026" in s3

    with pytest.raises(ValueError):
        normalize_timestamp("invalid_date_format")


def test_numeric_normalizer():
    # Exact satoshis without IEEE 754 float drift
    assert btc_to_satoshis("0.1") == 10_000_000
    assert btc_to_satoshis(0.517861) == 51_786_100
    assert satoshis_to_btc(100_000_000) == 1.0

    assert normalize_port(8333) == 8333
    assert normalize_port("50000") == 50000

    with pytest.raises(ValueError):
        normalize_port(0)
    with pytest.raises(ValueError):
        normalize_port(70000)


def test_bitcoin_normalizers():
    valid_tx = "7EBF86A7E63F07A69AA10B22709ACB168EE4A9DCE13C87F449285C94FCBE9271"
    assert normalize_txid(valid_tx) == valid_tx.lower()
    assert normalize_txid("UNLINKED_AMBIENT") is None
    assert normalize_txid("") is None

    with pytest.raises(ValueError):
        normalize_txid("too_short_txid")

    # Multi-address and multi-amount lists
    addrs = normalize_address_list("bc1qA;bc1qB;bc1qC")
    assert addrs == ["bc1qA", "bc1qB", "bc1qC"]

    btc_vals, sat_vals = normalize_amount_list("0.1;0.2;0.3")
    assert len(btc_vals) == 3
    assert sat_vals == [10_000_000, 20_000_000, 30_000_000]

    assert normalize_script_type("p2wpkh") == "P2WPKH"
    assert normalize_script_type("segwit_v0") == "P2WPKH"


def test_geo_normalizers():
    assert normalize_country_code("us") == "US"
    assert normalize_country_code("DE") == "DE"

    with pytest.raises(ValueError):
        normalize_country_code("ZZ_INVALID")

    assert normalize_asn("AS24940") == 24940
    assert normalize_asn("12345") == 12345

    with pytest.raises(ValueError):
        normalize_asn("not_an_asn")
