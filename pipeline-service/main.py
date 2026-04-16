"""
FastAPI Pipeline Service - Data ingestion and customer API.
Fetches data from Flask mock server and stores in PostgreSQL.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models.customer import Customer
from services.ingestion import IngestionService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup."""
    logger.info("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created successfully")
    yield


app = FastAPI(
    title="Pipeline Service",
    description="Data ingestion pipeline - Flask → PostgreSQL",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "pipeline-service"}


@app.post("/api/ingest")
async def ingest_data(db: Session = Depends(get_db)):
    """
    Ingest data from the Flask mock server into PostgreSQL.
    Fetches all paginated data and upserts into the database.
    """
    try:
        service = IngestionService(db)
        records_processed = await service.run_pipeline()
        return {
            "status": "success",
            "records_processed": records_processed
        }
    except Exception as e:
        logger.error(f"Ingestion failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Ingestion failed: {str(e)}"
        )


@app.get("/api/customers")
def get_customers(
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    db: Session = Depends(get_db),
):
    """
    Get paginated list of customers from the database.
    """
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = db.query(Customer).offset(offset).limit(limit).all()

    return {
        "data": [c.to_dict() for c in customers],
        "total": total,
        "page": page,
        "limit": limit
    }


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    """Get a single customer by ID from the database."""
    customer = db.query(Customer).filter(
        Customer.customer_id == customer_id
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail=f"Customer with id '{customer_id}' not found"
        )

    return {"data": customer.to_dict()}
