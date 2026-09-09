"""Validation engine for synthetic datasets.

Ensures strict structural, financial, network, and referential consistency.
Fails explicitly on data integrity violations with structured diagnostic reports.
"""

from datetime import datetime
import ipaddress
import re
from typing import Any, Dict, List, Optional
import pandas as pd


class DatasetValidationError(Exception):
    """Raised when generated synthetic dataset violates integrity or consistency rules."""

    def __init__(self, defects: List[str]):
        super().__init__(f"Dataset validation failed with {len(defects)} defect(s):\n" + "\n".join(f"- {d}" for d in defects))
        self.defects = defects


def validate_dataset(
    transactions_df: pd.DataFrame,
    inputs_df: pd.DataFrame,
    outputs_df: pd.DataFrame,
    network_obs_df: pd.DataFrame,
    addresses_df: pd.DataFrame,
    unified_obs_df: Optional[pd.DataFrame] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Execute complete validation checklist on generated dataset."""
    defects: List[str] = []

    # 1. Check Required Columns
    req_tx_cols = {"txid", "timestamp", "fee", "total_input", "total_output", "input_count", "output_count", "script_type", "scenario_id"}
    if not req_tx_cols.issubset(transactions_df.columns):
        defects.append(f"Transactions missing required columns: {req_tx_cols - set(transactions_df.columns)}")

    req_in_cols = {"txid", "input_index", "address", "amount", "amount_satoshis"}
    if not req_in_cols.issubset(inputs_df.columns):
        defects.append(f"Inputs missing required columns: {req_in_cols - set(inputs_df.columns)}")

    req_out_cols = {"txid", "output_index", "address", "amount", "amount_satoshis", "script_type"}
    if not req_out_cols.issubset(outputs_df.columns):
        defects.append(f"Outputs missing required columns: {req_out_cols - set(outputs_df.columns)}")

    req_net_cols = {"observation_id", "timestamp", "src_ip", "dst_ip", "src_port", "dst_port", "txid", "geo_country", "asn"}
    if not req_net_cols.issubset(network_obs_df.columns):
        defects.append(f"Network observations missing required columns: {req_net_cols - set(network_obs_df.columns)}")

    if defects:
        raise DatasetValidationError(defects)

    # 2. Uniqueness Checks
    if transactions_df["txid"].duplicated().any():
        dupes = transactions_df[transactions_df["txid"].duplicated()]["txid"].tolist()
        defects.append(f"Duplicate transaction IDs detected: {len(dupes)} occurrences (e.g. {dupes[:3]})")

    if inputs_df.duplicated(subset=["txid", "input_index"]).any():
        defects.append("Duplicate (txid, input_index) detected in transaction inputs")

    if outputs_df.duplicated(subset=["txid", "output_index"]).any():
        defects.append("Duplicate (txid, output_index) detected in transaction outputs")

    if network_obs_df["observation_id"].duplicated().any():
        defects.append("Duplicate observation_id detected in network observations")

    if addresses_df["address"].duplicated().any():
        defects.append("Duplicate address detected in addresses directory")

    # 3. Financial Non-Negativity & Conservation Checks
    if (transactions_df["fee"] < 0).any():
        defects.append("Negative transaction fee detected")

    if (inputs_df["amount"] <= 0).any():
        defects.append("Non-positive input amount detected")

    if (outputs_df["amount"] <= 0).any():
        defects.append("Non-positive output amount detected")

    # Value conservation per transaction: sum(inputs) == sum(outputs) + fee (within rounding margin)
    in_sums = inputs_df.groupby("txid")["amount"].sum().to_dict()
    out_sums = outputs_df.groupby("txid")["amount"].sum().to_dict()

    for _, row in transactions_df.iterrows():
        tx = row["txid"]
        fee = row["fee"]
        tot_in = in_sums.get(tx, 0.0)
        tot_out = out_sums.get(tx, 0.0)

        # Allow epsilon for floating point representation
        if abs(round(tot_in - (tot_out + fee), 7)) > 1e-6:
            defects.append(f"Value conservation violated on {tx}: In({tot_in}) != Out({tot_out}) + Fee({fee})")
            if len(defects) > 10:
                break

    # 4. Network Layer IP & Port Validation
    for ip_field in ["src_ip", "dst_ip"]:
        for idx, ip_str in enumerate(network_obs_df[ip_field]):
            try:
                ipaddress.ip_address(ip_str)
            except ValueError:
                defects.append(f"Invalid IP address syntax in {ip_field} row {idx}: '{ip_str}'")
                if len(defects) > 10:
                    break

    # Ports strictly between 1 and 65535
    if ((network_obs_df["src_port"] < 1) | (network_obs_df["src_port"] > 65535)).any():
        defects.append("Source port outside valid range [1, 65535]")

    if ((network_obs_df["dst_port"] < 1) | (network_obs_df["dst_port"] > 65535)).any():
        defects.append("Destination port outside valid range [1, 65535]")

    # Country codes: 2-letter uppercase
    invalid_countries = network_obs_df[~network_obs_df["geo_country"].astype(str).str.match(r"^[A-Z]{2}$")]
    if not invalid_countries.empty:
        defects.append(f"Invalid ISO country codes detected: {invalid_countries['geo_country'].unique().tolist()}")

    # ASNs: positive integers
    if (network_obs_df["asn"] <= 0).any():
        defects.append("Non-positive ASN value detected")

    # 5. Referential Integrity Checks
    tx_set = set(transactions_df["txid"])
    in_tx_diff = set(inputs_df["txid"]) - tx_set
    if in_tx_diff:
        defects.append(f"Inputs reference non-existent transactions: {len(in_tx_diff)} unmapped")

    out_tx_diff = set(outputs_df["txid"]) - tx_set
    if out_tx_diff:
        defects.append(f"Outputs reference non-existent transactions: {len(out_tx_diff)} unmapped")

    # Network observations referencing non-empty TXIDs must reference valid transactions
    linked_obs_txids = set(network_obs_df["txid"].dropna().unique())
    obs_tx_diff = linked_obs_txids - tx_set
    if obs_tx_diff:
        defects.append(f"Network observations reference unmapped TXIDs: {len(obs_tx_diff)} unmapped")

    # All inputs and outputs must be present in addresses table
    addr_set = set(addresses_df["address"])
    unmapped_in_addrs = set(inputs_df["address"]) - addr_set
    if unmapped_in_addrs:
        defects.append(f"Input addresses not in addresses catalog: {len(unmapped_in_addrs)} unmapped")

    unmapped_out_addrs = set(outputs_df["address"]) - addr_set
    if unmapped_out_addrs:
        defects.append(f"Output addresses not in addresses catalog: {len(unmapped_out_addrs)} unmapped")

    # 6. Temporal Checks
    for ts_col, df_name, df_obj in [
        ("timestamp", "transactions", transactions_df),
        ("timestamp", "network_observations", network_obs_df),
    ]:
        for ts_val in df_obj[ts_col]:
            try:
                dt = datetime.fromisoformat(ts_val)
                # If window boundaries provided, allow generous buffer for network propagation
                if start_time and dt < (start_time - pd.Timedelta(hours=2)):
                    defects.append(f"Timestamp earlier than window in {df_name}: {ts_val}")
                    break
                if end_time and dt > (end_time + pd.Timedelta(hours=2)):
                    defects.append(f"Timestamp later than window in {df_name}: {ts_val}")
                    break
            except Exception as e:
                defects.append(f"Unparseable ISO timestamp '{ts_val}' in {df_name}: {e}")
                break

    if defects:
        raise DatasetValidationError(defects)

    return {
        "status": "PASSED",
        "transactions_validated": len(transactions_df),
        "inputs_validated": len(inputs_df),
        "outputs_validated": len(outputs_df),
        "network_observations_validated": len(network_obs_df),
        "addresses_validated": len(addresses_df),
        "unified_observations_validated": len(unified_obs_df) if unified_obs_df is not None else 0,
    }
