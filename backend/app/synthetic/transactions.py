"""Bitcoin transaction construction with strict value conservation.

Ensures:
- total_input >= total_output + fee
- Strict non-negative amounts and fee values
- SAT / BTC consistency
"""

from datetime import datetime
import random
from typing import List, Optional, Tuple

from app.synthetic.entities import EntityGenerator
from app.synthetic.schemas import (
    TransactionRecord,
    TransactionInputRecord,
    TransactionOutputRecord,
)

SATOSHIS_PER_BTC = 100_000_000


def sat_to_btc(sat: int) -> float:
    """Convert Satoshis to floating-point BTC rounded to 8 decimal places."""
    return round(sat / SATOSHIS_PER_BTC, 8)


def btc_to_sat(btc: float) -> int:
    """Convert BTC to integer Satoshis."""
    return int(round(btc * SATOSHIS_PER_BTC))


class TransactionBuilder:
    """Builder for structurally valid synthetic Bitcoin transactions."""

    def __init__(self, rng: random.Random, entity_gen: EntityGenerator):
        self.rng = rng
        self.entity_gen = entity_gen

    def create_transaction(
        self,
        timestamp: datetime,
        input_addresses: List[str],
        output_targets: List[Tuple[str, int]],  # (address, satoshis)
        fee_satoshis: Optional[int] = None,
        script_type: str = "P2WPKH",
        scenario_id: str = "default",
        prev_txid_map: Optional[List[Tuple[str, int]]] = None,
    ) -> Tuple[TransactionRecord, List[TransactionInputRecord], List[TransactionOutputRecord]]:
        """Construct a validated Bitcoin transaction upholding value conservation."""
        txid = self.entity_gen.generate_txid()
        iso_ts = timestamp.isoformat()

        # Calculate outputs
        outputs: List[TransactionOutputRecord] = []
        total_out_sat = 0
        for idx, (addr, out_sat) in enumerate(output_targets):
            if out_sat < 546:  # Dust limit in satoshis
                out_sat = 546
            total_out_sat += out_sat
            outputs.append(
                TransactionOutputRecord(
                    txid=txid,
                    output_index=idx,
                    address=addr,
                    amount=sat_to_btc(out_sat),
                    amount_satoshis=out_sat,
                    script_type=script_type,
                )
            )

        # Estimate realistic fee if not specified: ~15-30 sat/vByte
        est_vbytes = 10 + len(input_addresses) * 68 + len(output_targets) * 31
        if fee_satoshis is None:
            fee_rate = self.rng.randint(12, 35)
            fee_sat = est_vbytes * fee_rate
        else:
            fee_sat = max(250, fee_satoshis)

        total_req_sat = total_out_sat + fee_sat

        # Distribute input funding across input addresses
        inputs: List[TransactionInputRecord] = []
        num_in = max(1, len(input_addresses))
        base_per_in = total_req_sat // num_in
        remainder = total_req_sat % num_in

        for idx, in_addr in enumerate(input_addresses):
            in_sat = base_per_in + (remainder if idx == 0 else 0)
            # Add small random buffer so input sum strictly >= output + fee
            in_sat += self.rng.randint(0, 1000)

            prev_tx = None
            prev_out_idx = None
            if prev_txid_map and idx < len(prev_txid_map):
                prev_tx, prev_out_idx = prev_txid_map[idx]
            else:
                prev_tx = self.entity_gen.generate_txid()
                prev_out_idx = self.rng.randint(0, 2)

            inputs.append(
                TransactionInputRecord(
                    txid=txid,
                    input_index=idx,
                    address=in_addr,
                    amount=sat_to_btc(in_sat),
                    amount_satoshis=in_sat,
                    prev_txid=prev_tx,
                    prev_output_index=prev_out_idx,
                )
            )

        total_in_sat = sum(inp.amount_satoshis for inp in inputs)
        # Recalculate exact fee as delta: inputs - outputs
        exact_fee_sat = total_in_sat - total_out_sat
        assert exact_fee_sat >= 0, "Value conservation violated"

        tx_record = TransactionRecord(
            txid=txid,
            timestamp=iso_ts,
            fee=sat_to_btc(exact_fee_sat),
            fee_satoshis=exact_fee_sat,
            total_input=sat_to_btc(total_in_sat),
            total_output=sat_to_btc(total_out_sat),
            input_count=len(inputs),
            output_count=len(outputs),
            script_type=script_type,
            scenario_id=scenario_id,
        )

        return tx_record, inputs, outputs
