"""Canonical field alias registry mapping external column and key variants.

SIH 26146 — NTRO
"""

from typing import Dict, Set

# Map from raw external alias (lowercase, stripped of underscores/hyphens) to canonical field name
RAW_TO_CANONICAL: Dict[str, str] = {
    # TXID
    "txid": "txid",
    "txhash": "txid",
    "hash": "txid",
    "transactionid": "txid",
    "transactionhash": "txid",
    "tx_id": "txid",
    "tx_hash": "txid",

    # Timestamps
    "timestamp": "timestamp",
    "time": "timestamp",
    "observedat": "timestamp",
    "blocktime": "timestamp",
    "datetime": "timestamp",
    "ts": "timestamp",

    # IP addresses
    "srcip": "src_ip",
    "sourceip": "src_ip",
    "srcaddr": "src_ip",
    "sourceaddress": "src_ip",
    "clientip": "src_ip",
    "dstip": "dst_ip",
    "destip": "dst_ip",
    "destinationip": "dst_ip",
    "dstaddr": "dst_ip",
    "destaddress": "dst_ip",
    "serverip": "dst_ip",

    # Ports
    "srcport": "src_port",
    "sourceport": "src_port",
    "sport": "src_port",
    "dstport": "dst_port",
    "destport": "dst_port",
    "destinationport": "dst_port",
    "dport": "dst_port",

    # Addresses
    "address": "address",
    "addr": "address",
    "walletaddress": "address",
    "wallet": "address",
    "inputaddresses": "input_addresses",
    "inputs": "input_addresses",
    "inaddresses": "input_addresses",
    "fromaddresses": "input_addresses",
    "outputaddresses": "output_addresses",
    "outputs": "output_addresses",
    "outaddresses": "output_addresses",
    "toaddresses": "output_addresses",

    # Financial amounts & fees
    "amount": "amount",
    "value": "amount",
    "valuebtc": "amount",
    "amounts": "amounts",
    "totalamount": "total_amount",
    "totalvalue": "total_amount",
    "totalinput": "total_input",
    "totaloutput": "total_output",
    "inputcount": "input_count",
    "outputcount": "output_count",
    "inputindex": "input_index",
    "outputindex": "output_index",
    "prevtxid": "prev_txid",
    "prevoutputindex": "prev_output_index",
    "fee": "fee",
    "minerfee": "fee",
    "txfee": "fee",
    "feebtc": "fee",

    # Script & address types
    "scripttype": "script_type",
    "addresstype": "address_type",
    "type": "script_type",

    # Geography & Network
    "geocountry": "geo_country",
    "country": "geo_country",
    "countrycode": "geo_country",
    "isocountry": "geo_country",
    "asn": "asn",
    "asnumber": "asn",
    "autonomoussystem": "asn",
    "packetsizebytes": "packet_size_bytes",
    "packetsize": "packet_size_bytes",
    "relayprotocol": "relay_protocol",
    "protocol": "relay_protocol",

    # Observations & Counts
    "observationid": "observation_id",
    "obsid": "observation_id",
    "id": "observation_id",
    "observationtype": "observation_type",
    "txcount": "tx_count",
    "firstseen": "first_seen",
    "lastseen": "last_seen",
}


def resolve_canonical_alias(raw_name: str) -> str:
    """Normalize raw header/key and resolve to canonical field name.

    Returns the normalized canonical field name, or the clean raw name if unmapped.
    """
    cleaned = raw_name.strip().lower().replace("_", "").replace("-", "")
    return RAW_TO_CANONICAL.get(cleaned, raw_name.strip())
