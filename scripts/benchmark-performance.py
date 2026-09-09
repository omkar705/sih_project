"""Empirical performance and memory benchmarking utility for Phase 13 Release.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

Produces strictly observed, hardware-measured metrics:
- Dataset size (transactions, network observations, total records)
- Hardware / Environment (OS platform, CPU core count, Python version)
- Execution durations per pipeline stage
- Total pipeline execution latency and throughput (records/second)
- Peak resident memory (RSS in MB via standard resource.getrusage)
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import sys
import time
from typing import Any, Dict

# Ensure backend root is on Python path
sys.path.insert(0, "/app")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.db.session import get_session_factory
from app.pipeline.contracts import PipelineStatus
from app.pipeline.orchestrator import PipelineOrchestrator
from app.pipeline.scenarios import DatasetTier, generate_tiered_dataset


def get_peak_rss_mb() -> float:
    """Return peak resident set size (RSS) in megabytes for the current process."""
    try:
        import resource
        # On Linux, ru_maxrss is in kilobytes; divide by 1024 to get MB
        usage_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(usage_kb / 1024.0, 2)
    except Exception:
        return 0.0


def run_benchmark() -> Dict[str, Any]:
    """Execute end-to-end benchmark and measure execution time, throughput, and memory."""
    print("==================================================================")
    print("Starting Empirical Performance Benchmark (Phase 13 Release)")
    print("==================================================================")

    env_info = {
        "platform": platform.platform(),
        "processor": platform.processor() or "unknown",
        "cpu_count": os.cpu_count(),
        "python_version": platform.python_version(),
    }
    print(f"Environment: {env_info['platform']} | CPUs: {env_info['cpu_count']} | Python: {env_info['python_version']}")

    import tempfile
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        dataset_dir = tmp_path / "benchmark_dataset"
        manifest_dir = tmp_path / "manifests"

        # 1. Dataset Generation Benchmark
        t0 = time.perf_counter()
        gen_result = generate_tiered_dataset(
            tier=DatasetTier.SMALL,
            output_dir=str(dataset_dir),
            seed=42,
        )
        gen_duration_sec = round(time.perf_counter() - t0, 3)
        rec_counts = gen_result.get("record_counts", {})
        tx_count = rec_counts.get("transactions", 0)
        net_count = rec_counts.get("network_observations", 0)
        total_records = tx_count + net_count
        print(f"[+] Synthetic Data Generation ({tx_count} txs, {net_count} net obs): {gen_duration_sec}s")

        tx_file = dataset_dir / "transactions.csv"
        net_file = dataset_dir / "network_observations.csv"
        obs_file = dataset_dir / "observations.csv"

        # 2. End-to-End 8-Stage Pipeline Benchmark
        orchestrator = PipelineOrchestrator(
            session_factory=get_session_factory(),
            manifest_dir=str(manifest_dir),
        )

        t_pipe = time.perf_counter()
        manifest = orchestrator.run_pipeline(
            input_files=[tx_file, net_file, obs_file],
            dataset_name="perf_benchmark_run",
            seed=42,
        )
        total_pipeline_sec = round(time.perf_counter() - t_pipe, 3)

        assert manifest.overall_status == PipelineStatus.SUCCESS

        stage_timings = {}
        for s_name, s_data in manifest.stages.items():
            stage_timings[s_name] = {
                "duration_seconds": round(s_data.duration_seconds or 0.0, 3),
                "status": s_data.status.value,
            }
            print(f"  -> Stage {s_name}: {s_data.duration_seconds:.3f}s ({s_data.status.value})")

        print(f"[+] Total 8-Stage Pipeline Execution: {total_pipeline_sec}s")

        peak_rss_mb = get_peak_rss_mb()
        throughput = round(total_records / max(total_pipeline_sec, 0.001), 1)

        results = {
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "benchmark_type": "empirical_observed_pipeline_benchmark",
            "environment": env_info,
            "configuration": {
                "tier": "SMALL",
                "random_seed": 42,
                "stages_count": 8,
                "offline_mode": True,
            },
            "dataset_size": {
                "transactions": tx_count,
                "network_observations": net_count,
                "total_records": total_records,
            },
            "execution_metrics": {
                "generation_duration_seconds": gen_duration_sec,
                "total_pipeline_duration_seconds": total_pipeline_sec,
                "throughput_records_per_second": throughput,
                "peak_resident_memory_mb": peak_rss_mb,
            },
            "stages": stage_timings,
        }

        output_path = Path("data/evaluation/reports/performance_benchmark_summary.json")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        print("==================================================================")
        print(f"Throughput: {results['execution_metrics']['throughput_records_per_second']} records/sec")
        print(f"Peak Resident Memory: {results['execution_metrics']['peak_resident_memory_mb']} MB")
        print(f"Benchmark report saved to: {output_path}")
        print("==================================================================")
        return results


if __name__ == "__main__":
    run_benchmark()
