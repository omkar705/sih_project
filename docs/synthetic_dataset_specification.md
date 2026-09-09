# Synthetic Dataset Specification & Methodology

**Platform Identity**: Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform  
**SIH Problem Statement**: SIH 26146 — AI-Powered Monitoring & Analysis of Bitcoin Transaction Traffic  
**Stakeholder**: National Technical Research Organisation (NTRO)  
**Document Type**: Scientific Specification & Data Dictionary (Phase 1)  

---

## 1. Scientific Principles & Caveats

> [!CAUTION]
> **Mandatory Scientific Framing**:
> 1. **Synthetic Nature**: All entities, wallet addresses, transactions, cryptographic hashes, network packets, IP addresses, and timestamps in this dataset are purely synthetic. They do NOT represent real individuals, active mainnet Bitcoin transactions, or actual law enforcement intercepts.
> 2. **Evaluation of Injected Behaviors**: Suspicious-like scenarios are deliberately designed algorithmic benchmarks. Detection of these synthetic patterns demonstrates that an analytical system can identify the structural morphologies we explicitly generated; it does **NOT** establish real-world criminal detection accuracy.
> 3. **IP Observations != Identity**: IP addresses represent transient network relay observation points (e.g. public nodes, proxies, NAT endpoints), never legal persons or verified transaction creators.
> 4. **Network Observation != Origin**: Capturing a transaction gossip packet does not prove that the emitting peer created the transaction.
> 5. **Bitcoin Address != Person**: Bitcoin addresses are cryptographic public key hashes/scripts, not human identities.
> 6. **Ground Truth != Model Feature**: Ground truth exists exclusively for scientific benchmarking, test validation, and evaluation. It must never be exposed as an input feature to analytical models.

---

## 2. Generated Output Schema

The engine outputs 6 CSV files and 1 audit JSON manifest under `data/generated/`:

### A. `transactions.csv` (Normalized Transactions)
| Field | Type | Description |
| :--- | :--- | :--- |
| `txid` | String (Hex 64) | Unique SHA-256 transaction identifier |
| `timestamp` | String (ISO-8601 UTC) | Confirmation/broadcast timestamp |
| `fee` | Float (BTC) | Miner transaction fee in BTC |
| `fee_satoshis` | Integer | Miner transaction fee in Satoshis |
| `total_input` | Float (BTC) | Sum of input amounts |
| `total_output` | Float (BTC) | Sum of output amounts |
| `input_count` | Integer | Number of funding inputs |
| `output_count` | Integer | Number of recipient/change outputs |
| `script_type` | String | Script type (`P2PKH`, `P2SH`, `P2WPKH`, `P2TR`) |
| `scenario_id` | String | Behavioral simulation scenario identifier |

### B. `transaction_inputs.csv` (Inputs / Spends)
| Field | Type | Description |
| :--- | :--- | :--- |
| `txid` | String (Hex 64) | Transaction spending the funds |
| `input_index` | Integer | 0-indexed input position |
| `address` | String | Source Bitcoin address |
| `amount` | Float (BTC) | Input value in BTC |
| `amount_satoshis` | Integer | Input value in Satoshis |
| `prev_txid` | String (Hex 64) | Previous transaction containing spent UTXO |
| `prev_output_index` | Integer | Output index from previous transaction |

### C. `transaction_outputs.csv` (Outputs / UTXOs)
| Field | Type | Description |
| :--- | :--- | :--- |
| `txid` | String (Hex 64) | Transaction creating the output |
| `output_index` | Integer | 0-indexed output position |
| `address` | String | Recipient Bitcoin address |
| `amount` | Float (BTC) | Output value in BTC |
| `amount_satoshis` | Integer | Output value in Satoshis |
| `script_type` | String | Output script type (`P2WPKH`, `P2TR`, etc.) |

### D. `network_observations.csv` (P2P Network Telemetry)
| Field | Type | Description |
| :--- | :--- | :--- |
| `observation_id` | String | Unique synthetic observation identifier (`obs_...`) |
| `timestamp` | String (ISO-8601 UTC) | Network telemetry timestamp |
| `src_ip` | String (IPv4) | Source peer IP address |
| `dst_ip` | String (IPv4) | Destination peer IP address |
| `src_port` | Integer | Source port (ephemeral or standard) |
| `dst_port` | Integer | Destination port (standard Bitcoin P2P 8333) |
| `txid` | String (Hex 64) | Correlated transaction ID (or null for ambient gossip) |
| `geo_country` | String (ISO 3166-1 alpha-2) | Geolocation country code |
| `asn` | Integer | Autonomous System Number |
| `packet_size_bytes` | Integer | Observed packet payload size in bytes |
| `relay_protocol` | String | Network protocol (`bitcoin-p2p`) |
| `scenario_id` | String | Generating scenario ID |

### E. `addresses.csv` (Unique Address Directory)
| Field | Type | Description |
| :--- | :--- | :--- |
| `address` | String | Unique Bitcoin address string |
| `address_type` | String | Script format (`P2PKH`, `P2SH`, `P2WPKH`, `P2TR`) |
| `first_seen` | String (ISO-8601 UTC) | Earliest activity timestamp |
| `last_seen` | String (ISO-8601 UTC) | Latest activity timestamp |
| `tx_count` | Integer | Total transaction occurrences |

### F. `observations.csv` (Unified Flat SIH-Compatible Schema)
Denormalized flat observation dataset directly mapping the SIH problem statement fields: `timestamp`, `src_ip`, `dst_ip`, `src_port`, `dst_port`, `txid`, `input_addresses`, `output_addresses`, `amounts`, `total_amount`, `fee`, `script_type`, `geo_country`, `asn`, `observation_type`.

### G. `ground_truth.csv` (Isolated Simulation Labels)
| Field | Type | Description |
| :--- | :--- | :--- |
| `entity_type` | String | `transaction`, `address`, `network_observation` |
| `entity_id` | String | Identifier being labeled |
| `scenario_id` | String | Behavioral simulation scenario ID |
| `scenario_category` | String | `benign` or `suspicious_like` |
| `behavioral_label` | String | Detailed behavioral taxonomy tag |
| `rationale` | String | Generation rationale and structural anomaly features |

---

## 3. Scenario Taxonomy & Behavioral Parameters

The engine implements 11 distinct scenarios across benign and suspicious-like categories:

```
                          SCENARIO TAXONOMY
                                  |
         +------------------------+------------------------+
         |                                                 |
       BENIGN                                       SUSPICIOUS-LIKE
         |                                                 |
  1. normal_low_frequency                           5. burst_activity
  2. exchange_high_volume                           6. rapid_multihop
  3. normal_fan_out                                 7. high_fan_in
  4. normal_fan_in                                  8. high_fan_out
                                                    9. layering_chain
                                                    10. coordinated_activity
                                                    11. unusual_temporal_association
```

### Scenario Specifications

| Scenario ID | Category | Structure | Temporal Profile | Network Profile |
| :--- | :--- | :--- | :--- | :--- |
| `normal_low_frequency` | Benign | 1-2 inputs -> 1-2 outputs (0.01 - 0.5 BTC) | Sporadic Poisson distribution | Diverse relay nodes, typical ports |
| `exchange_high_volume` | Benign | Multi-input -> 8-16 outputs (5 - 25 BTC) | Steady daytime batch intervals | Multiple vantage peers observing broadcast |
| `normal_fan_out` | Benign | 1-2 corporate inputs -> 10-18 employee outputs | Standard business diurnal hours | Corporate ASN, standard P2P ports |
| `normal_fan_in` | Benign | 8-16 small UTXO inputs -> 1 vault output | Off-peak consolidation hours | Single source peer endpoint |
| `burst_activity` | Suspicious-Like | 12-20 transactions of uniform amounts | Micro-burst: concentrated in < 90s | Clustered subnet / single relay source |
| `rapid_multihop` | Suspicious-Like | 4-6 sequential hops: A -> B -> C -> D -> E | Rapid intervals: 15-45s per hop | Transient single-use addresses |
| `high_fan_in` | Suspicious-Like | 18-30 disparate inputs swept into 1 sink | Narrow time window (sweeping) | Multiple source IPs converging on single target |
| `high_fan_out` | Suspicious-Like | Large deposit fragmented into 20-32 outputs | Rapid scattering | Broadcast simultaneously |
| `layering_chain` | Suspicious-Like | Peeling chain: payment + change recurring | Sequential hops (30-90s deltas) | Repeated change output consumption |
| `coordinated_activity` | Suspicious-Like | 4-7 distinct entities executing in sync | Synchronized (within +/- 2 seconds) | Multiple countries/ASNs, identical amounts |
| `unusual_temporal_association` | Suspicious-Like | Skewed gossip-to-block inclusion offsets | Abnormal night hours (03:00-04:00) | Known hosting/VPN ASNs |

---

## 4. Reproducibility & Cryptographic Integrity

- **Deterministic Seeding**: Every random operation is derived strictly from a master integer seed using Python's `random.Random(seed)`.
- **Bitwise Output Equivalence**: Running the generator twice with the same seed and parameters produces bitwise-identical CSV and JSON files with identical SHA-256 hashes.
- **Audit Manifest**: Each generation run writes `dataset_manifest.json` recording generation parameters, record counts, and SHA-256 cryptographic digests for every file.

---

## 5. Execution Commands

Generate the default deterministic dataset:
```bash
python -m app.synthetic.generate --seed 42 --output-dir data/generated
```

Customize time window:
```bash
python -m app.synthetic.generate --seed 42 --output-dir data/generated --window-hours 48.0
```
