import os
import urllib.parse
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# =====================================================================
# PRODUCTION DATABASE CONFIGURATION (SUPABASE)
# =====================================================================
DB_USER = "postgres"
DB_PASSWORD = "Qazwsxplmokn@#29"  # Paste your raw password here (special characters are safe)
DB_HOST = "db.zzrktrjtcpemhupbdlvu.supabase.co:5432"  # Your exact Supabase host and direct port
DB_NAME = "postgres"

# Automatically URL-encode the password to safely handle special characters (#, @, [, ], etc.)
escaped_password = urllib.parse.quote_plus(DB_PASSWORD)

# Assemble the perfect production connection string with mandatory cloud SSL mode
PRODUCTION_DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{escaped_password}@{DB_HOST}/{DB_NAME}?sslmode=require"

# Connect to cloud-hosted PostgreSQL database natively with production stability flags
engine = create_engine(
    PRODUCTION_DATABASE_URL, 
    pool_pre_ping=True,  # Disconnects and recycles stale connections automatically
    pool_size=5,         # Maintains a base pool of 5 connections
    max_overflow=10      # Dynamically scales up to 10 extra connections during traffic spikes
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Define the production Database Table Structure
class TenderModel(Base):
    __tablename__ = "tenders"

    id = Column(Integer, primary_key=True, index=True)
    tender_id = Column(String, unique=True, index=True)
    item_category = Column(String)
    base_quantity = Column(Integer)
    quantity_accounting_unit = Column(Integer)
    consignee_location_postal_code = Column(String)
    estimated_value = Column(Float, nullable=True)
    emd_required = Column(Boolean)
    past_experience_years_required = Column(Integer, nullable=True)
    startup_exemption_allowed = Column(Boolean)
    mse_exemption_allowed = Column(Boolean)
    oem_authorization_mandatory = Column(Boolean)
    required_atc_declarations = Column(JSON) 

# Auto-generate this table directly inside your live Supabase cloud workspace on startup
Base.metadata.create_all(bind=engine)

# Initialize FastAPI App
app = FastAPI(title="GeM Tender Copilot - Production Engine")

# Data Validation Schema (Pydantic Model)
class TenderSchema(BaseModel):
    tender_id: str
    item_category: str
    base_quantity: int
    quantity_accounting_unit: int
    consignee_location_postal_code: str
    estimated_value: Optional[float] = None
    emd_required: bool
    past_experience_years_required: Optional[int] = None
    startup_exemption_allowed: bool
    mse_exemption_allowed: bool
    oem_authorization_mandatory: bool
    required_atc_declarations: List[str]

# API Endpoint: Save incoming tender to cloud database
@app.post("/api/tenders")
def save_tender(tender_data: TenderSchema):
    db = SessionLocal()
    try:
        existing_tender = db.query(TenderModel).filter(TenderModel.tender_id == tender_data.tender_id).first()
        if existing_tender:
            raise HTTPException(status_code=400, detail="Tender already processed in database.")

        new_tender = TenderModel(
            tender_id=tender_data.tender_id,
            item_category=tender_data.item_category,
            base_quantity=tender_data.base_quantity,
            quantity_accounting_unit=tender_data.quantity_accounting_unit,
            consignee_location_postal_code=tender_data.consignee_location_postal_code,
            estimated_value=tender_data.estimated_value,
            emd_required=tender_data.emd_required,
            past_experience_years_required=tender_data.past_experience_years_required,
            startup_exemption_allowed=tender_data.startup_exemption_allowed,
            mse_exemption_allowed=tender_data.mse_exemption_allowed,
            oem_authorization_mandatory=tender_data.oem_authorization_mandatory,
            required_atc_declarations=tender_data.required_atc_declarations
        )
        
        db.add(new_tender)
        db.commit()
        return {"status": "success", "message": f"Tender {tender_data.tender_id} pushed live to cloud database!"}
    except Exception as e:
        db.rollback()
        if isinstance(e, HTTPException): 
            raise e
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

# API Endpoint: Fetch all stored tenders for display on your application dashboard
@app.get("/api/tenders")
def get_all_tenders():
    db = SessionLocal()
    tenders = db.query(TenderModel).all()
    db.close()
    
    return [{
        "tender_id": t.tender_id,
        "item_category": t.item_category,
        "total_calculated_quantity": t.base_quantity * t.quantity_accounting_unit,
        "estimated_value": t.estimated_value,
        "consignee_location_postal_code": t.consignee_location_postal_code,
        "is_blocked_for_startups": not t.startup_exemption_allowed
    } for t in tenders]