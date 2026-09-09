"""Pytest fixtures for Phase 2 ingestion pipeline tests.

SIH 26146 — NTRO
"""

import pytest

SAMPLE_VALID_CSV = """observation_id,timestamp,src_ip,dst_ip,src_port,dst_port,txid,input_addresses,output_addresses,amounts,total_amount,fee,script_type,geo_country,asn,observation_type
obs_001,2026-03-01T01:00:00Z,192.168.1.10,10.0.0.1,50000,8333,7ebf86a7e63f07a69aa10b22709acb168ee4a9dce13c87f449285c94fcbe9271,bc1qv62cdkdvqhhpnn8la66kkm48tamht2mcjmjx9x,bc1q6eqhwj3sn60q6zqpfh542m0evermgcte52mwxg,0.5,0.5,0.0001,P2WPKH,US,20473,blockchain_linked_relay
obs_002,2026-03-01T01:05:00Z,192.168.1.11,10.0.0.2,50001,8333,UNLINKED_AMBIENT,,,0.0,0.0,0.0,NONE,DE,24940,ambient_p2p_gossip
"""

SAMPLE_VALID_JSON_ARRAY = """[
  {
    "observation_id": "obs_json_01",
    "timestamp": "2026-03-01T02:00:00Z",
    "src_ip": "172.16.0.5",
    "dst_ip": "10.0.0.1",
    "src_port": 52000,
    "dst_port": 8333,
    "txid": "b317180d0a59035db992a6cace1b8121d1d1153c2ade768d3f32288d1c72517f",
    "input_addresses": "bc1q2h2sx8wqzq0z7hcftz6w50653yh8rtwzeyajn5",
    "output_addresses": "bc1q4qcnxd06lrf39zw6ha9xgeyrmg0js5e55u3wyv",
    "amounts": "0.45",
    "total_amount": 0.45,
    "fee": 0.00005,
    "script_type": "P2WPKH",
    "geo_country": "US",
    "asn": 7018,
    "observation_type": "blockchain_linked_relay"
  }
]"""

SAMPLE_VALID_NDJSON = """{"observation_id": "obs_nd_01", "timestamp": "2026-03-01T03:00:00Z", "src_ip": "198.51.100.1", "dst_ip": "10.0.0.1", "src_port": 54000, "dst_port": 8333, "txid": "700e703f0272be9a89a8ca5ef4c74c69e735169cad6f267001f5951f033c01ff", "total_amount": 1.25, "fee": 0.0001, "script_type": "P2WPKH", "geo_country": "NL", "asn": 1103, "observation_type": "blockchain_linked_relay"}
{"observation_id": "obs_nd_02", "timestamp": "2026-03-01T03:05:00Z", "src_ip": "198.51.100.2", "dst_ip": "10.0.0.2", "src_port": 54001, "dst_port": 8333, "txid": "UNLINKED_AMBIENT", "total_amount": 0.0, "fee": 0.0, "script_type": "NONE", "geo_country": "NL", "asn": 1103, "observation_type": "ambient_p2p_gossip"}
"""

SAMPLE_VALID_XML = """<?xml version="1.0" encoding="utf-8"?>
<observations>
  <observation>
    <observation_id>obs_xml_01</observation_id>
    <timestamp>2026-03-01T04:00:00Z</timestamp>
    <src_ip>203.0.113.15</src_ip>
    <dst_ip>10.0.0.1</dst_ip>
    <src_port>56000</src_port>
    <dst_port>8333</dst_port>
    <txid>1422bc4bd6299a10cedc90d5979dd33c5196cc01a84de75ed484cd3abf9089ae</txid>
    <total_amount>0.85</total_amount>
    <fee>0.00004</fee>
    <script_type>P2WPKH</script_type>
    <geo_country>FR</geo_country>
    <asn>12322</asn>
    <observation_type>blockchain_linked_relay</observation_type>
  </observation>
</observations>
"""

MALICIOUS_XXE_XML = """<?xml version="1.0"?>
<!DOCTYPE test [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<records>
  <record>
    <observation_id>&xxe;</observation_id>
    <timestamp>2026-03-01T00:00:00Z</timestamp>
  </record>
</records>
"""

MALICIOUS_ENTITY_BOMB_XML = """<?xml version="1.0"?>
<!DOCTYPE lolz [
  <!ENTITY lol "lol">
  <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">
  <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">
  <!ENTITY lol4 "&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;&lol3;">
]>
<records>
  <record>
    <data>&lol4;</data>
  </record>
</records>
"""


@pytest.fixture
def sample_csv_text() -> str:
    return SAMPLE_VALID_CSV


@pytest.fixture
def sample_json_array_text() -> str:
    return SAMPLE_VALID_JSON_ARRAY


@pytest.fixture
def sample_ndjson_text() -> str:
    return SAMPLE_VALID_NDJSON


@pytest.fixture
def sample_xml_text() -> str:
    return SAMPLE_VALID_XML


@pytest.fixture
def malicious_xxe_xml() -> str:
    return MALICIOUS_XXE_XML


@pytest.fixture
def malicious_entity_bomb_xml() -> str:
    return MALICIOUS_ENTITY_BOMB_XML
