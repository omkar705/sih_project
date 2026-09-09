"""Authoritative XML adapter and security verification tests.

SIH 26146 — NTRO
"""

import io
import pytest
from app.ingestion.adapters.xml_adapter import XMLAdapter
from app.ingestion.exceptions import MalformedInputSyntaxError, XMLSecurityViolationError


def test_valid_xml_parsing(sample_xml_text):
    adapter = XMLAdapter()
    records = list(adapter.parse_stream(io.StringIO(sample_xml_text)))

    assert len(records) == 1
    # Verify 1-based record index
    assert records[0].record_index == 1
    assert records[0].raw_data["observation_id"] == "obs_xml_01"
    assert records[0].raw_data["src_ip"] == "203.0.113.15"
    assert records[0].raw_data["total_amount"] == "0.85"


def test_xxe_external_entity_defense(malicious_xxe_xml):
    """Explicitly verify that XML containing external entity declaration is rejected
    without accessing local files or expanding external references.
    """
    adapter = XMLAdapter()
    with pytest.raises(XMLSecurityViolationError) as exc_info:
        list(adapter.parse_stream(io.StringIO(malicious_xxe_xml)))

    # Confirm rejection due to DTD / Entity forbidding
    err_str = str(exc_info.value)
    assert "DTDForbidden" in err_str or "EntitiesForbidden" in err_str or "ExternalReferenceForbidden" in err_str


def test_entity_bomb_billion_laughs_defense(malicious_entity_bomb_xml):
    """Explicitly verify that recursive entity expansion bombs are rejected safely
    without CPU hang or memory exhaustion.
    """
    adapter = XMLAdapter()
    with pytest.raises(XMLSecurityViolationError) as exc_info:
        list(adapter.parse_stream(io.StringIO(malicious_entity_bomb_xml)))

    err_str = str(exc_info.value)
    assert "DTDForbidden" in err_str or "EntitiesForbidden" in err_str


def test_malformed_xml_syntax():
    adapter = XMLAdapter()
    unclosed_xml = "<records><record><id>1</record>"  # Unclosed <records>
    with pytest.raises(MalformedInputSyntaxError):
        list(adapter.parse_stream(io.StringIO(unclosed_xml)))


def test_bounded_memory_element_clearing():
    """Verify that multiple XML records stream iteratively with 1-based index."""
    xml_multi = """<records>
      <record><id>1</id><val>A</val></record>
      <record><id>2</id><val>B</val></record>
      <record><id>3</id><val>C</val></record>
    </records>"""
    adapter = XMLAdapter()
    records = list(adapter.parse_stream(io.StringIO(xml_multi)))

    assert len(records) == 3
    assert [r.record_index for r in records] == [1, 2, 3]
    assert records[0].raw_data["val"] == "A"
    assert records[2].raw_data["val"] == "C"
