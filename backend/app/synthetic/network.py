"""Synthetic network observation generator modeling Bitcoin P2P telemetry.

Strictly models network telemetry as transient relay observations with realistic ambiguity.
"""

from datetime import datetime
import random
from typing import List, Optional
import uuid

from app.synthetic.entities import EntityGenerator
from app.synthetic.schemas import NetworkObservationRecord


class NetworkObservationGenerator:
    """Generator for network-layer observations (IP/port/timing/ASN/country)."""

    def __init__(self, rng: random.Random, entity_gen: EntityGenerator):
        self.rng = rng
        self.entity_gen = entity_gen

    def generate_observation_for_tx(
        self,
        txid: str,
        timestamp: datetime,
        scenario_id: str,
        src_ip: Optional[str] = None,
        asn: Optional[int] = None,
        country: Optional[str] = None,
    ) -> NetworkObservationRecord:
        """Create a network observation witnessing transaction propagation."""
        obs_id = f"obs_{uuid.UUID(int=self.rng.getrandbits(128)).hex[:12]}"

        if src_ip is None or asn is None or country is None:
            src_ip, asn, country = self.entity_gen.generate_ip_endpoint()

        # Destination node is typically an observed listening peer (e.g., observer relay node)
        dst_ip, _, _ = self.entity_gen.generate_ip_endpoint()

        # Ephemeral source port (49152 - 65535) or standard P2P port
        src_port = self.rng.choice([
            8333,  # Outgoing P2P node
            self.rng.randint(49152, 65535),  # Ephemeral client port
        ])
        dst_port = 8333  # Standard Bitcoin mainnet P2P listening port

        # Typical transaction payload size in bytes: ~220 to 1200 bytes
        packet_size = self.rng.randint(220, 1100)

        return NetworkObservationRecord(
            observation_id=obs_id,
            timestamp=timestamp.isoformat(),
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=src_port,
            dst_port=dst_port,
            txid=txid,
            geo_country=country,
            asn=asn,
            packet_size_bytes=packet_size,
            relay_protocol="bitcoin-p2p",
            scenario_id=scenario_id,
        )

    def generate_ambient_p2p_gossip(
        self, timestamp: datetime, scenario_id: str = "ambient_noise"
    ) -> NetworkObservationRecord:
        """Create an uncorrelated ambient P2P observation (version, ping, addr, getheaders)."""
        obs_id = f"obs_p2p_{uuid.UUID(int=self.rng.getrandbits(128)).hex[:12]}"
        src_ip, asn, country = self.entity_gen.generate_ip_endpoint()
        dst_ip, _, _ = self.entity_gen.generate_ip_endpoint()

        src_port = self.rng.randint(49152, 65535)
        dst_port = 8333
        packet_size = self.rng.randint(64, 450)

        return NetworkObservationRecord(
            observation_id=obs_id,
            timestamp=timestamp.isoformat(),
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=src_port,
            dst_port=dst_port,
            txid=None,  # Intentionally null: models ambient non-transaction traffic
            geo_country=country,
            asn=asn,
            packet_size_bytes=packet_size,
            relay_protocol="bitcoin-p2p",
            scenario_id=scenario_id,
        )
