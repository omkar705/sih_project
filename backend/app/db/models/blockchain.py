"""SQLAlchemy models for confirmed Bitcoin transactions, inputs, outputs, addresses, and associations.

SIH 26146 — NTRO
Offline-First Evidence-Centric Bitcoin Investigative Intelligence Platform

NOTE: In strict compliance with scientific isolation principles, these models contain zero
ground-truth simulation labels (scenario_id, behavioral_label, rationale).
Financial amounts are strictly stored as integer Satoshis (BIGINT) and exact BTC (NUMERIC(16, 8)).
"""

from sqlalchemy import (
    BigInteger,
    CHAR,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column

from app.db.base import Base


class BlockchainTransactionModel(Base):
    """Persisted confirmed Bitcoin blockchain transaction.
    
    Script types are authoritatively modeled at the output level (TransactionOutputModel).
    """

    __tablename__ = "blockchain_transactions"

    txid: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    canonical_content_hash: Mapped[str] = mapped_column(CHAR(64), nullable=False)
    block_timestamp: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    fee_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("fee_satoshis >= 0", name="ck_tx_fee_satoshis"),
        nullable=False,
    )
    fee_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("fee_btc >= 0.0", name="ck_tx_fee_btc"),
        nullable=False,
    )
    total_input_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("total_input_satoshis >= 0", name="ck_tx_total_input_satoshis"),
        nullable=False,
    )
    total_input_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("total_input_btc >= 0.0", name="ck_tx_total_input_btc"),
        nullable=False,
    )
    total_output_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("total_output_satoshis >= 0", name="ck_tx_total_output_satoshis"),
        nullable=False,
    )
    total_output_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("total_output_btc >= 0.0", name="ck_tx_total_output_btc"),
        nullable=False,
    )
    input_count: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("input_count >= 1", name="ck_tx_input_count"),
        nullable=False,
    )
    output_count: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("output_count >= 1", name="ck_tx_output_count"),
        nullable=False,
    )
    dominant_script_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    inputs = relationship("TransactionInputModel", back_populates="transaction", cascade="all, delete-orphan")
    outputs = relationship("TransactionOutputModel", back_populates="transaction", cascade="all, delete-orphan")
    address_links = relationship("AddressTransactionModel", back_populates="transaction", cascade="all, delete-orphan")


class TransactionInputModel(Base):
    """Spending input linking to previous transaction output."""

    __tablename__ = "transaction_inputs"
    __table_args__ = (
        UniqueConstraint("txid", "input_index", name="uq_tx_input"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    txid: Mapped[str] = mapped_column(
        CHAR(64),
        ForeignKey("blockchain_transactions.txid", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    input_index: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("input_index >= 0", name="ck_tx_input_index"),
        nullable=False,
    )
    address: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    amount_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("amount_satoshis >= 0", name="ck_tx_input_satoshis"),
        nullable=False,
    )
    amount_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("amount_btc >= 0.0", name="ck_tx_input_btc"),
        nullable=False,
    )
    prev_txid: Mapped[str | None] = mapped_column(CHAR(64), nullable=True)
    prev_output_index: Mapped[int | None] = mapped_column(
        Integer,
        CheckConstraint("prev_output_index >= 0", name="ck_tx_input_prev_index"),
        nullable=True,
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    transaction = relationship("BlockchainTransactionModel", back_populates="inputs")


class TransactionOutputModel(Base):
    """Created output creating new UTXO. Authoritative location of script format."""

    __tablename__ = "transaction_outputs"
    __table_args__ = (
        UniqueConstraint("txid", "output_index", name="uq_tx_output"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    txid: Mapped[str] = mapped_column(
        CHAR(64),
        ForeignKey("blockchain_transactions.txid", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    output_index: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("output_index >= 0", name="ck_tx_output_index"),
        nullable=False,
    )
    address: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    amount_satoshis: Mapped[int] = mapped_column(
        BigInteger,
        CheckConstraint("amount_satoshis >= 0", name="ck_tx_output_satoshis"),
        nullable=False,
    )
    amount_btc: Mapped[float] = mapped_column(
        Numeric(16, 8),
        CheckConstraint("amount_btc >= 0.0", name="ck_tx_output_btc"),
        nullable=False,
    )
    script_type: Mapped[str] = mapped_column(String(20), nullable=False)  # P2PKH, P2SH, P2WPKH, P2TR
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    transaction = relationship("BlockchainTransactionModel", back_populates="outputs")


class BlockchainAddressModel(Base):
    """Persistent catalog of observed Bitcoin addresses and temporal activity bounds."""

    __tablename__ = "blockchain_addresses"

    address: Mapped[str] = mapped_column(String(100), primary_key=True)
    address_type: Mapped[str] = mapped_column(String(20), nullable=False)
    first_seen: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    last_seen: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    tx_count: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("tx_count >= 1", name="ck_address_tx_count"),
        nullable=False,
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    transaction_links = relationship("AddressTransactionModel", back_populates="address_ref", cascade="all, delete-orphan")


class AddressTransactionModel(Base):
    """Deterministic junction table tracking distinct (address, txid) relationships.
    
    Provides mathematically idempotent address transaction counting:
    repeated ingestion of identical transactions never inflates tx_count.
    """

    __tablename__ = "address_transactions"

    address: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("blockchain_addresses.address", ondelete="CASCADE"),
        primary_key=True,
    )
    txid: Mapped[str] = mapped_column(
        CHAR(64),
        ForeignKey("blockchain_transactions.txid", ondelete="CASCADE"),
        primary_key=True,
    )
    seen_at: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    address_ref = relationship("BlockchainAddressModel", back_populates="transaction_links")
    transaction = relationship("BlockchainTransactionModel", back_populates="address_links")
