"""
Ingestion service - Fetches customer data from Flask mock server
and upserts into PostgreSQL.
"""

import os
import logging
from datetime import date, datetime
from decimal import Decimal

import httpx
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from models.customer import Customer

logger = logging.getLogger(__name__)

MOCK_SERVER_URL = os.getenv("MOCK_SERVER_URL", "http://mock-server:5000")


class IngestionService:
    """Service to ingest customer data from the Flask mock server."""

    def __init__(self, db: Session):
        self.db = db

    async def fetch_all_customers(self) -> list[dict]:
        """
        Fetch all customers from the Flask mock server,
        handling pagination automatically.
        """
        all_customers = []
        page = 1
        limit = 10

        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                url = f"{MOCK_SERVER_URL}/api/customers?page={page}&limit={limit}"
                logger.info(f"Fetching page {page} from {url}")

                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                customers = data.get("data", [])
                if not customers:
                    break

                all_customers.extend(customers)

                total = data.get("total", 0)
                if page * limit >= total:
                    break

                page += 1

        logger.info(f"Fetched {len(all_customers)} customers total")
        return all_customers

    def _parse_date(self, date_str: str | None) -> date | None:
        """Parse a date string to a date object."""
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return None

    def _parse_datetime(self, dt_str: str | None) -> datetime | None:
        """Parse a datetime string to a datetime object."""
        if not dt_str:
            return None
        try:
            return datetime.fromisoformat(dt_str)
        except (ValueError, TypeError):
            return None

    def upsert_customers(self, customers: list[dict]) -> int:
        """
        Upsert customers into the database.
        Uses PostgreSQL ON CONFLICT to update existing records.
        Returns the number of records processed.
        """
        if not customers:
            return 0

        records_processed = 0

        for customer_data in customers:
            stmt = insert(Customer).values(
                customer_id=customer_data["customer_id"],
                first_name=customer_data["first_name"],
                last_name=customer_data["last_name"],
                email=customer_data["email"],
                phone=customer_data.get("phone"),
                address=customer_data.get("address"),
                date_of_birth=self._parse_date(customer_data.get("date_of_birth")),
                account_balance=Decimal(str(customer_data["account_balance"])) if customer_data.get("account_balance") is not None else None,
                created_at=self._parse_datetime(customer_data.get("created_at")),
            ).on_conflict_do_update(
                index_elements=["customer_id"],
                set_={
                    "first_name": customer_data["first_name"],
                    "last_name": customer_data["last_name"],
                    "email": customer_data["email"],
                    "phone": customer_data.get("phone"),
                    "address": customer_data.get("address"),
                    "date_of_birth": self._parse_date(customer_data.get("date_of_birth")),
                    "account_balance": Decimal(str(customer_data["account_balance"])) if customer_data.get("account_balance") is not None else None,
                    "created_at": self._parse_datetime(customer_data.get("created_at")),
                },
            )
            self.db.execute(stmt)
            records_processed += 1

        self.db.commit()
        logger.info(f"Upserted {records_processed} customer records")
        return records_processed

    async def run_pipeline(self) -> int:
        """
        Run the full ingestion pipeline:
        1. Fetch all customers from Flask mock server
        2. Upsert into PostgreSQL
        Returns the number of records processed.
        """
        customers = await self.fetch_all_customers()
        return self.upsert_customers(customers)
