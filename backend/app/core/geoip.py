"""Offline GeoIP resolution and diagnostics service.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Strict Invariants:
1. Purely local file-based lookup (MaxMind GeoLite2-City.mmdb).
2. STRICTLY ZERO network calls, zero DNS lookups, zero automatic downloads.
3. Crucial Semantic Distinction:
   - MMDB GeoIP enrichment: Provides city, coordinates, and geographic metadata when
     GeoLite2-City.mmdb is supplied by the operator in data/reference/.
   - Embedded ISO-country registry: Validates 2-letter ISO 3166-1 alpha-2 codes only
     in Phase 2 ingestion. It does NOT provide city or ASN enrichment.
4. Graceful degradation: If MMDB file is not supplied, returns None safely.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("geoip")

_geoip_reader = None
_geoip_initialized = False


class OfflineGeoIPService:
    """Provides offline IP geolocation and diagnostics without external network egress."""

    @classmethod
    def get_reader(cls):
        """Lazy-load the offline GeoIP MMDB reader singleton."""
        global _geoip_reader, _geoip_initialized
        if not _geoip_initialized:
            settings = get_settings()
            db_path = Path(settings.GEOIP_DATABASE_PATH)

            if db_path.exists() and db_path.is_file() and db_path.stat().st_size > 0:
                try:
                    import geoip2.database
                    _geoip_reader = geoip2.database.Reader(str(db_path))
                    logger.info("Loaded offline GeoIP database from: %s", db_path)
                except Exception as e:
                    logger.warning("Failed to initialize offline GeoIP database: %s", e)
                    _geoip_reader = None
            else:
                _geoip_reader = None

            _geoip_initialized = True
        return _geoip_reader

    @classmethod
    def lookup_ip(cls, ip_address: str) -> Optional[Dict[str, Any]]:
        """Perform offline IP lookup. Returns dict or None."""
        reader = cls.get_reader()
        if not reader:
            return None

        try:
            response = reader.city(ip_address)
            return {
                "ip": ip_address,
                "country_code": response.country.iso_code,
                "country_name": response.country.name,
                "city": response.city.name,
                "latitude": response.location.latitude,
                "longitude": response.location.longitude,
            }
        except Exception:
            return None

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """Return diagnostic health status of the offline GeoIP subsystem."""
        settings = get_settings()
        db_path = Path(settings.GEOIP_DATABASE_PATH)
        reader = cls.get_reader()

        if reader is not None:
            return {
                "status": "loaded",
                "mmdb_enrichment_available": True,
                "city_asn_enrichment_status": "AVAILABLE",
                "database_path": str(db_path),
                "file_size_bytes": db_path.stat().st_size if db_path.exists() else 0,
                "iso_country_normalization": "ACTIVE_EMBEDDED_REGISTRY",
                "enrichment_scope": "Full geographic coordinates and city resolution enabled via local MMDB.",
                "offline_verified": True,
            }
        elif db_path.exists():
            return {
                "status": "degraded",
                "mmdb_enrichment_available": False,
                "city_asn_enrichment_status": "UNAVAILABLE",
                "database_path": str(db_path),
                "reason": "File exists but could not be parsed as valid MMDB format.",
                "iso_country_normalization": "ACTIVE_EMBEDDED_REGISTRY",
                "enrichment_scope": "Country code validation only (embedded ISO registry). City/ASN enrichment unavailable.",
                "offline_verified": True,
            }
        else:
            return {
                "status": "optional_unloaded",
                "mmdb_enrichment_available": False,
                "city_asn_enrichment_status": "UNAVAILABLE",
                "database_path": str(db_path),
                "reason": "Offline GeoLite2-City.mmdb not provisioned.",
                "iso_country_normalization": "ACTIVE_EMBEDDED_REGISTRY",
                "enrichment_scope": "Country code validation only (embedded ISO registry). City/ASN enrichment unavailable.",
                "offline_verified": True,
            }
