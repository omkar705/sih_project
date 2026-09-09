"""Tests for database connectivity verification and offline failure modes."""

from unittest.mock import MagicMock, patch
from sqlalchemy.exc import OperationalError
from app.db.session import check_db_connection


def test_db_check_reports_unavailable_on_connection_failure():
    """Verify check_db_connection fails gracefully with diagnostics and does NOT fall back to SQLite."""
    # When PostgreSQL is unreachable on test port
    with patch("app.db.session.get_engine") as mock_get_engine:
        mock_engine = MagicMock()
        mock_engine.connect.side_effect = OperationalError("connection refused", {}, Exception("refused"))
        mock_get_engine.return_value = mock_engine

        result = check_db_connection()
        assert result["status"] == "unavailable"
        assert result["engine"] == "postgresql"
        assert "Failed to connect to PostgreSQL" in result["error"]
        # Ensure no sqlite engine was substituted
        assert result["engine"] != "sqlite"


def test_db_check_reports_healthy_on_successful_query():
    """Verify check_db_connection reports healthy when SELECT 1 succeeds."""
    with patch("app.db.session.get_engine") as mock_get_engine:
        mock_engine = MagicMock()
        mock_conn = MagicMock()
        mock_result = MagicMock()
        mock_result.fetchone.return_value = (1,)
        mock_conn.execute.return_value = mock_result
        mock_engine.connect.return_value.__enter__.return_value = mock_conn
        mock_get_engine.return_value = mock_engine

        result = check_db_connection()
        assert result["status"] == "healthy"
        assert result["engine"] == "postgresql"
        assert result["offline_verified"] is True
        assert "latency_ms" in result
