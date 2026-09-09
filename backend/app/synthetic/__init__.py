"""Synthetic Dataset Engine for Bitcoin Transaction and Network Observation Traffic.

SIH 26146 — AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic
National Technical Research Organisation (NTRO)

Phase 1: Deterministic, Scenario-Driven Synthetic Dataset Engine
"""

__version__ = "1.0.0"

from app.synthetic.config import GeneratorConfig
from app.synthetic.generate import generate_dataset

__all__ = ["GeneratorConfig", "generate_dataset", "__version__"]
