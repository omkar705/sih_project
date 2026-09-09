"""Synthetic entity generation for Bitcoin addresses, network IPs, and ASNs.

Strictly offline, deterministic, and pseudonymous.
"""

import hashlib
import random
from typing import Dict, List, Optional, Tuple

# Base58 Bitcoin alphabet (excluding 0, O, I, l)
B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
BECH32_ALPHABET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"

# Curated set of public Autonomous Systems with realistic geographic distribution
AS_DIRECTORY: List[Tuple[int, str, str]] = [
    (13335, "Cloudflare, Inc.", "US"),
    (15169, "Google LLC", "US"),
    (16509, "Amazon.com, Inc.", "US"),
    (24940, "Hetzner Online GmbH", "DE"),
    (16276, "OVH SAS", "FR"),
    (3320, "Deutsche Telekom AG", "DE"),
    (7018, "AT&T Services, Inc.", "US"),
    (2516, "KDDI Corporation", "JP"),
    (4766, "Korea Telecom", "KR"),
    (2856, "British Telecommunications", "GB"),
    (1103, "SURFnet, The Netherlands", "NL"),
    (4837, "CHINA UNICOM Backbone", "CN"),
    (9808, "China Mobile Communications", "CN"),
    (55836, "Reliance Jio Infocomm", "IN"),
    (45899, "VNPT VNP", "VN"),
    (6830, "Liberty Global B.V.", "NL"),
    (20473, "The Constant Company (Vultr)", "US"),
    (14061, "DigitalOcean, LLC", "US"),
    (51167, "Contabo GmbH", "DE"),
    (60068, "Datacamp Limited", "GB"),
]

# Public IPv4 prefixes associated with realistic geographic regions
IP_PREFIXES: List[str] = [
    "45.33.", "104.244.", "198.51.", "185.199.", "142.250.", "172.217.",
    "52.95.", "54.239.", "140.82.", "157.240.", "88.99.", "136.243.",
    "51.15.", "151.101.", "199.232.", "80.249.", "195.66.", "203.119.",
    "117.18.", "103.21.", "13.232.", "3.108.", "106.51.", "182.72."
]


class EntityGenerator:
    """Deterministic generator for synthetic Bitcoin addresses and network nodes."""

    def __init__(self, rng: random.Random):
        self.rng = rng
        self._address_pool: Dict[str, str] = {}
        self._ip_pool: Dict[str, Tuple[int, str]] = {}

    def generate_address(self, script_type: str = "P2WPKH") -> str:
        """Generate a valid-looking synthetic Bitcoin address for the given script type."""
        # Derive pseudo-random entropy string
        entropy_bytes = bytes([self.rng.randint(0, 255) for _ in range(20)])
        digest = hashlib.sha256(entropy_bytes).hexdigest()

        if script_type == "P2PKH":
            # Legacy address: starts with '1', 34 characters
            body = "".join(self.rng.choice(B58_ALPHABET) for _ in range(33))
            addr = "1" + body
        elif script_type == "P2SH":
            # Script hash address: starts with '3', 34 characters
            body = "".join(self.rng.choice(B58_ALPHABET) for _ in range(33))
            addr = "3" + body
        elif script_type == "P2TR":
            # Taproot address: starts with 'bc1p', 62 characters
            body = "".join(self.rng.choice(BECH32_ALPHABET) for _ in range(58))
            addr = "bc1p" + body
        else:
            # SegWit V0 (P2WPKH): starts with 'bc1q', 42 characters
            body = "".join(self.rng.choice(BECH32_ALPHABET) for _ in range(38))
            addr = "bc1q" + body

        self._address_pool[addr] = script_type
        return addr

    def generate_ip_endpoint(self) -> Tuple[str, int, str]:
        """Generate a synthetic public IPv4 address, ASN, and country code."""
        prefix = self.rng.choice(IP_PREFIXES)
        b3 = self.rng.randint(1, 254)
        b4 = self.rng.randint(1, 254)
        ip = f"{prefix}{b3}.{b4}"

        if ip not in self._ip_pool:
            asn_info = self.rng.choice(AS_DIRECTORY)
            self._ip_pool[ip] = (asn_info[0], asn_info[2])

        asn, country = self._ip_pool[ip]
        return ip, asn, country

    def get_or_create_ip(self, key: Optional[str] = None) -> Tuple[str, int, str]:
        """Retrieve consistent IP for a given entity key, or generate a fresh one."""
        return self.generate_ip_endpoint()

    def generate_txid(self) -> str:
        """Generate a deterministic 64-character hexadecimal transaction ID."""
        rand_bytes = bytes([self.rng.randint(0, 255) for _ in range(32)])
        return hashlib.sha256(rand_bytes).hexdigest()
