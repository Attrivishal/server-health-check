import os
import unittest

from src.health_monitor import PostgresHistoryStore


@unittest.skipUnless(
    os.getenv("SHC_RUN_POSTGRES_INTEGRATION") == "1"
    and os.getenv("DATABASE_URL"),
    "set SHC_RUN_POSTGRES_INTEGRATION=1 and DATABASE_URL for PostgreSQL integration",
)
class PostgresIntegrationTests(unittest.TestCase):
    def test_migration_schema_and_history_round_trip(self):
        store = PostgresHistoryStore(os.environ["DATABASE_URL"])
        self.addCleanup(store.close)

        store.record_check("integration", "healthy", 12.5, 0, "integration check")
        store.record_transition("integration", "ready", "healthy", "integration ready")

        history = store.recent(limit=10)
        self.assertTrue(
            any(row["service"] == "integration" for row in history["checks"])
        )
        self.assertTrue(
            any(row["service"] == "integration" for row in history["transitions"])
        )
