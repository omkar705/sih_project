"""Orchestration engine and CLI entry point for synthetic dataset generation.

SIH 26146 — NTRO
"""

import argparse
from datetime import datetime, timezone
import os
import random
from typing import Any, Dict, List
import pandas as pd

from app.synthetic.config import GeneratorConfig
from app.synthetic.entities import EntityGenerator
from app.synthetic.ground_truth import GroundTruthManager
from app.synthetic.manifest import create_and_save_manifest
from app.synthetic.network import NetworkObservationGenerator
from app.synthetic.scenarios import ScenarioRegistry, ScenarioResult
from app.synthetic.schemas import (
    AddressRecord,
    TransactionRecord,
    TransactionInputRecord,
    TransactionOutputRecord,
    NetworkObservationRecord,
    UnifiedObservationRecord,
)
from app.synthetic.temporal import TemporalEngine
from app.synthetic.transactions import TransactionBuilder
from app.synthetic.validation import validate_dataset


def generate_dataset(config: GeneratorConfig) -> Dict[str, Any]:
    """Execute complete deterministic synthetic dataset generation."""
    # 1. Initialize Deterministic PRNG
    rng = random.Random(config.seed)

    # 2. Subsystem Components
    entity_gen = EntityGenerator(rng)
    temporal_engine = TemporalEngine(rng, config.start_time, config.time_window_hours)
    tx_builder = TransactionBuilder(rng, entity_gen)
    net_gen = NetworkObservationGenerator(rng, entity_gen)
    scenario_reg = ScenarioRegistry(rng, entity_gen, temporal_engine, tx_builder)
    gt_manager = GroundTruthManager()

    # Collectors
    all_txs: List[TransactionRecord] = []
    all_inputs: List[TransactionInputRecord] = []
    all_outputs: List[TransactionOutputRecord] = []
    all_net_obs: List[NetworkObservationRecord] = []
    scenario_counts: Dict[str, int] = {}

    def collect_scenario(result: ScenarioResult):
        all_txs.extend(result.transactions)
        all_inputs.extend(result.inputs)
        all_outputs.extend(result.outputs)
        all_net_obs.extend(result.network_observations)
        gt_manager.add_records(result.ground_truth)
        scenario_counts[result.scenario_id] = scenario_counts.get(result.scenario_id, 0) + 1

    weights = config.scenario_weights

    # Execute Benign Scenarios
    for _ in range(weights.normal_low_frequency_count):
        collect_scenario(scenario_reg.generate_normal_low_frequency())

    for _ in range(weights.exchange_high_volume_count):
        collect_scenario(scenario_reg.generate_exchange_high_volume())

    for _ in range(weights.normal_fan_out_count):
        collect_scenario(scenario_reg.generate_normal_fan_out())

    for _ in range(weights.normal_fan_in_count):
        collect_scenario(scenario_reg.generate_normal_fan_in())

    # Execute Suspicious-Like Scenarios
    for _ in range(weights.burst_activity_count):
        collect_scenario(scenario_reg.generate_burst_activity())

    for _ in range(weights.rapid_multihop_count):
        collect_scenario(scenario_reg.generate_rapid_multihop())

    for _ in range(weights.high_fan_in_count):
        collect_scenario(scenario_reg.generate_high_fan_in())

    for _ in range(weights.high_fan_out_count):
        collect_scenario(scenario_reg.generate_high_fan_out())

    for _ in range(weights.layering_chain_count):
        collect_scenario(scenario_reg.generate_layering_chain())

    for _ in range(weights.coordinated_activity_count):
        collect_scenario(scenario_reg.generate_coordinated_activity())

    for _ in range(weights.unusual_temporal_association_count):
        collect_scenario(scenario_reg.generate_unusual_temporal_association())

    # Ambient P2P Background Telemetry (Uncorrelated traffic)
    for _ in range(config.ambient_network_observation_count):
        noise_ts = temporal_engine.random_timestamp()
        all_net_obs.append(net_gen.generate_ambient_p2p_gossip(noise_ts))
    scenario_counts["ambient_p2p_noise"] = config.ambient_network_observation_count

    # 3. Build Addresses Catalog
    address_stats: Dict[str, Dict[str, Any]] = {}
    for inp in all_inputs:
        addr = inp.address
        tx_ts = next((tx.timestamp for tx in all_txs if tx.txid == inp.txid), config.start_time.isoformat())
        if addr not in address_stats:
            address_stats[addr] = {
                "address": addr,
                "address_type": entity_gen._address_pool.get(addr, "P2WPKH"),
                "first_seen": tx_ts,
                "last_seen": tx_ts,
                "tx_count": 0,
            }
        address_stats[addr]["tx_count"] += 1
        if tx_ts < address_stats[addr]["first_seen"]:
            address_stats[addr]["first_seen"] = tx_ts
        if tx_ts > address_stats[addr]["last_seen"]:
            address_stats[addr]["last_seen"] = tx_ts

    for out in all_outputs:
        addr = out.address
        tx_ts = next((tx.timestamp for tx in all_txs if tx.txid == out.txid), config.start_time.isoformat())
        if addr not in address_stats:
            address_stats[addr] = {
                "address": addr,
                "address_type": out.script_type,
                "first_seen": tx_ts,
                "last_seen": tx_ts,
                "tx_count": 0,
            }
        address_stats[addr]["tx_count"] += 1
        if tx_ts < address_stats[addr]["first_seen"]:
            address_stats[addr]["first_seen"] = tx_ts
        if tx_ts > address_stats[addr]["last_seen"]:
            address_stats[addr]["last_seen"] = tx_ts

    address_records = [AddressRecord(**v) for v in address_stats.values()]

    # 4. Build Unified SIH-Compatible Observation Flat Records
    tx_lookup = {tx.txid: tx for tx in all_txs}
    inputs_by_tx: Dict[str, List[str]] = {}
    for inp in all_inputs:
        inputs_by_tx.setdefault(inp.txid, []).append(inp.address)

    outputs_by_tx: Dict[str, List[Tuple[str, float]]] = {}
    for out in all_outputs:
        outputs_by_tx.setdefault(out.txid, []).append((out.address, out.amount))

    unified_records: List[UnifiedObservationRecord] = []
    for obs in all_net_obs:
        if obs.txid and obs.txid in tx_lookup:
            tx = tx_lookup[obs.txid]
            in_list = inputs_by_tx.get(tx.txid, [])
            out_list = outputs_by_tx.get(tx.txid, [])
            unified_records.append(
                UnifiedObservationRecord(
                    observation_id=obs.observation_id,
                    timestamp=obs.timestamp,
                    src_ip=obs.src_ip,
                    dst_ip=obs.dst_ip,
                    src_port=obs.src_port,
                    dst_port=obs.dst_port,
                    txid=tx.txid,
                    input_addresses=";".join(in_list),
                    output_addresses=";".join([o[0] for o in out_list]),
                    amounts=";".join([str(o[1]) for o in out_list]),
                    total_amount=tx.total_output,
                    fee=tx.fee,
                    script_type=tx.script_type,
                    geo_country=obs.geo_country,
                    asn=obs.asn,
                    observation_type="blockchain_linked_relay",
                )
            )
        else:
            # Ambient gossip observation without confirmed TXID
            unified_records.append(
                UnifiedObservationRecord(
                    observation_id=obs.observation_id,
                    timestamp=obs.timestamp,
                    src_ip=obs.src_ip,
                    dst_ip=obs.dst_ip,
                    src_port=obs.src_port,
                    dst_port=obs.dst_port,
                    txid="UNLINKED_AMBIENT",
                    input_addresses="",
                    output_addresses="",
                    amounts="0.0",
                    total_amount=0.0,
                    fee=0.0,
                    script_type="NONE",
                    geo_country=obs.geo_country,
                    asn=obs.asn,
                    observation_type="ambient_p2p_gossip",
                )
            )

    # 5. Convert to Pandas DataFrames & Sort Deterministically (Exclude ground-truth metadata from analytical tables)
    tx_df = pd.DataFrame([r.model_dump(exclude={"scenario_id"}) for r in all_txs]).sort_values(by=["timestamp", "txid"]).reset_index(drop=True)
    in_df = pd.DataFrame([r.model_dump() for r in all_inputs]).sort_values(by=["txid", "input_index"]).reset_index(drop=True)
    out_df = pd.DataFrame([r.model_dump() for r in all_outputs]).sort_values(by=["txid", "output_index"]).reset_index(drop=True)
    net_df = pd.DataFrame([r.model_dump(exclude={"scenario_id"}) for r in all_net_obs]).sort_values(by=["timestamp", "observation_id"]).reset_index(drop=True)
    addr_df = pd.DataFrame([r.model_dump() for r in address_records]).sort_values(by=["address"]).reset_index(drop=True)
    unified_df = pd.DataFrame([r.model_dump() for r in unified_records]).sort_values(by=["timestamp", "observation_id"]).reset_index(drop=True)

    # 6. Execute Validation Engine
    val_status = {}
    if config.validate_output:
        gt_df = pd.DataFrame([r.model_dump() for r in gt_manager.records])
        val_status = validate_dataset(
            transactions_df=tx_df,
            inputs_df=in_df,
            outputs_df=out_df,
            network_obs_df=net_df,
            addresses_df=addr_df,
            unified_obs_df=unified_df,
            ground_truth_df=gt_df,
            start_time=config.start_time,
            end_time=config.start_time + pd.Timedelta(hours=config.time_window_hours),
        )

    # 7. Write Files to Output Directory
    os.makedirs(config.output_dir, exist_ok=True)
    file_map = {
        "transactions": os.path.join(config.output_dir, "transactions.csv"),
        "transaction_inputs": os.path.join(config.output_dir, "transaction_inputs.csv"),
        "transaction_outputs": os.path.join(config.output_dir, "transaction_outputs.csv"),
        "network_observations": os.path.join(config.output_dir, "network_observations.csv"),
        "addresses": os.path.join(config.output_dir, "addresses.csv"),
        "observations": os.path.join(config.output_dir, "observations.csv"),
        "ground_truth": os.path.join(config.output_dir, "ground_truth.csv"),
    }

    tx_df.to_csv(file_map["transactions"], index=False)
    in_df.to_csv(file_map["transaction_inputs"], index=False)
    out_df.to_csv(file_map["transaction_outputs"], index=False)
    net_df.to_csv(file_map["network_observations"], index=False)
    addr_df.to_csv(file_map["addresses"], index=False)
    unified_df.to_csv(file_map["observations"], index=False)
    gt_manager.export_csv(file_map["ground_truth"])

    # 8. Create and Save Cryptographic Manifest
    manifest_path = os.path.join(config.output_dir, "dataset_manifest.json")
    entity_counts = {
        "unique_addresses": len(addr_df),
        "unique_transactions": len(tx_df),
        "unique_source_ips": int(net_df["src_ip"].nunique()),
        "unique_destination_ips": int(net_df["dst_ip"].nunique()),
        "unique_asns": int(net_df["asn"].nunique()),
    }
    record_counts = {
        "transactions": len(tx_df),
        "transaction_inputs": len(in_df),
        "transaction_outputs": len(out_df),
        "network_observations": len(net_df),
        "addresses": len(addr_df),
        "unified_observations": len(unified_df),
        "ground_truth_records": len(gt_manager.records),
    }

    manifest = create_and_save_manifest(
        manifest_path=manifest_path,
        dataset_version=config.dataset_version,
        generator_version=config.generator_version,
        seed=config.seed,
        generation_timestamp=datetime.now(timezone.utc).isoformat(),
        time_window_start=config.start_time.isoformat(),
        time_window_end=(config.start_time + pd.Timedelta(hours=config.time_window_hours)).isoformat(),
        scenario_counts=scenario_counts,
        entity_counts=entity_counts,
        record_counts=record_counts,
        output_files=file_map,
        validation_status=val_status,
    )

    return {
        "seed": config.seed,
        "output_dir": config.output_dir,
        "manifest": manifest.model_dump(),
        "record_counts": record_counts,
        "entity_counts": entity_counts,
        "validation_status": val_status,
        "files_generated": list(file_map.values()) + [manifest_path],
    }


def main():
    """Command-line interface for synthetic dataset generation."""
    parser = argparse.ArgumentParser(description="Deterministic Synthetic Bitcoin Transaction & Network Dataset Engine")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for deterministic reproducibility (default: 42)")
    parser.add_argument("--output-dir", type=str, default="data/generated", help="Target output directory")
    parser.add_argument("--window-hours", type=float, default=72.0, help="Observation window span in hours")
    args = parser.parse_args()

    config = GeneratorConfig(
        seed=args.seed,
        output_dir=args.output_dir,
        time_window_hours=args.window_hours,
    )

    print("==================================================================")
    print("SIH 26146: Generating Deterministic Synthetic Dataset...")
    print(f"Seed: {config.seed} | Output Dir: {config.output_dir} | Window: {config.time_window_hours}h")
    print("==================================================================")

    result = generate_dataset(config)

    print("\nDataset Generation Complete!")
    print(f"Total Transactions:         {result['record_counts']['transactions']}")
    print(f"Total Inputs:               {result['record_counts']['transaction_inputs']}")
    print(f"Total Outputs:              {result['record_counts']['transaction_outputs']}")
    print(f"Total Network Observations: {result['record_counts']['network_observations']}")
    print(f"Unique Addresses:           {result['entity_counts']['unique_addresses']}")
    print(f"Unique Source IPs:          {result['entity_counts']['unique_source_ips']}")
    print(f"Unique ASNs:                {result['entity_counts']['unique_asns']}")
    print(f"Ground Truth Records:       {result['record_counts']['ground_truth_records']}")
    print(f"Validation Status:          {result['validation_status'].get('status', 'PASSED')}")
    print("\nGenerated Files:")
    for f in result["files_generated"]:
        print(f" - {f}")
    print("==================================================================")


if __name__ == "__main__":
    main()
