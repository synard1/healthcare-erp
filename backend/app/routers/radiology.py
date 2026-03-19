from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from pydantic import BaseModel
from datetime import date, datetime
from app.dependencies import get_current_user, get_db
from app.models.user import User

router = APIRouter(prefix="/api/radiology", tags=["radiology"])

# Pydantic Models
class RadiologyOrderBase(BaseModel):
    placer_order_number: Optional[str] = None
    accession_number: str
    patient_id: str
    patient_name: str
    patient_dob: Optional[date] = None
    patient_sex: Optional[str] = None
    referring_physician: Optional[str] = None
    requested_procedure: Optional[str] = None
    modality: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    priority: str = "ROUTINE"

class RadiologyOrderCreate(RadiologyOrderBase):
    pass

class RadiologyOrder(RadiologyOrderBase):
    id: str
    hospital_id: str
    order_status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class RadiologyProcedureBase(BaseModel):
    procedure_name: str
    procedure_code: Optional[str] = None
    modality: str
    scheduled_at: Optional[datetime] = None
    accession_number: Optional[str] = None
    body_part: Optional[str] = None
    laterality: Optional[str] = None
    instructions: Optional[str] = None

class RadiologyProcedureCreate(RadiologyProcedureBase):
    order_id: str

class RadiologyProcedure(RadiologyProcedureBase):
    id: str
    hospital_id: str
    order_id: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class WorklistItem(BaseModel):
    id: str
    accession_number: str
    patient_id: str
    patient_name: str
    modality: str
    scheduled_at: Optional[datetime] = None
    sps_status: str
    study_instance_uid: Optional[str] = None

    class Config:
        from_attributes = True

class PACSStudy(BaseModel):
    id: str
    study_instance_uid: str
    accession_number: Optional[str] = None
    patient_id: str
    patient_name: str
    study_date: Optional[date] = None
    study_description: Optional[str] = None
    number_of_series: int
    number_of_instances: int
    storage_size: int

    class Config:
        from_attributes = True

class RadiologyReportBase(BaseModel):
    study_instance_uid: Optional[str] = None
    order_id: Optional[str] = None
    report_type: Optional[str] = None
    report_body: Optional[str] = None
    findings: Optional[str] = None
    impression: Optional[str] = None
    recommendations: Optional[str] = None

class RadiologyReportCreate(RadiologyReportBase):
    patient_id: str
    patient_name: str

class RadiologyReport(RadiologyReportBase):
    id: str
    hospital_id: str
    report_id: str
    report_status: str
    radiologist_id: Optional[str] = None
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# API Endpoints

@router.get("/orders", response_model=List[RadiologyOrder])
async def get_radiology_orders(
    skip: int = 0,
    limit: int = 100,
    patient_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get radiology orders with filtering"""
    query = """
    SELECT * FROM radiology_orders 
    WHERE hospital_id = $1
    AND ($2::text IS NULL OR patient_id = $2)
    AND ($3::text IS NULL OR order_status = $3)
    ORDER BY created_at DESC
    LIMIT $4 OFFSET $5
    """
    
    result = await db.fetch(query, current_user.hospital_id, patient_id, status, limit, skip)
    return result

@router.post("/orders", response_model=RadiologyOrder)
async def create_radiology_order(
    order: RadiologyOrderCreate,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Create a new radiology order"""
    query = """
    INSERT INTO radiology_orders (
        hospital_id, placer_order_number, accession_number, patient_id,
        patient_name, patient_dob, patient_sex, referring_physician,
        requested_procedure, modality, scheduled_at, priority
    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
    RETURNING *
    """
    
    result = await db.fetchrow(query, 
        current_user.hospital_id, order.placer_order_number, order.accession_number,
        order.patient_id, order.patient_name, order.patient_dob, order.patient_sex,
        order.referring_physician, order.requested_procedure, order.modality,
        order.scheduled_at, order.priority
    )
    
    return result

@router.get("/orders/{order_id}", response_model=RadiologyOrder)
async def get_radiology_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get specific radiology order"""
    query = "SELECT * FROM radiology_orders WHERE id = $1 AND hospital_id = $2"
    result = await db.fetchrow(query, order_id, current_user.hospital_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return result

@router.put("/orders/{order_id}", response_model=RadiologyOrder)
async def update_radiology_order(
    order_id: str,
    order_update: RadiologyOrderCreate,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Update radiology order"""
    query = """
    UPDATE radiology_orders SET
        placer_order_number = $1, accession_number = $2, patient_id = $3,
        patient_name = $4, patient_dob = $5, patient_sex = $6,
        referring_physician = $7, requested_procedure = $8, modality = $9,
        scheduled_at = $10, priority = $11, updated_at = NOW()
    WHERE id = $12 AND hospital_id = $13
    RETURNING *
    """
    
    result = await db.fetchrow(query,
        order_update.placer_order_number, order_update.accession_number,
        order_update.patient_id, order_update.patient_name, order_update.patient_dob,
        order_update.patient_sex, order_update.referring_physician,
        order_update.requested_procedure, order_update.modality,
        order_update.scheduled_at, order_update.priority,
        order_id, current_user.hospital_id
    )
    
    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    
    return result

@router.get("/worklist/{modality}", response_model=List[WorklistItem])
async def get_worklist_for_modality(
    modality: str,
    ae_title: Optional[str] = Query(None),
    worklist_date: date = Query(default_factory=date.today),
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get DICOM worklist for specific modality"""
    query = """
    SELECT * FROM radiology_worklist_items
    WHERE hospital_id = $1 AND modality = $2
    AND ($3::text IS NULL OR scheduled_station_ae_title = $3)
    AND scheduled_procedure_step_start_date = $4
    AND is_active = TRUE
    ORDER BY scheduled_procedure_step_start_time
    """
    
    result = await db.fetch(query, current_user.hospital_id, modality, ae_title, worklist_date)
    return result

@router.get("/pacs/studies", response_model=List[PACSStudy])
async def get_pacs_studies(
    patient_id: Optional[str] = None,
    study_date: Optional[date] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get PACS studies with filtering"""
    query = """
    SELECT * FROM pacs_studies
    WHERE hospital_id = $1
    AND ($2::text IS NULL OR patient_id = $2)
    AND ($3::date IS NULL OR study_date = $3)
    ORDER BY study_date DESC, created_at DESC
    LIMIT $4 OFFSET $5
    """
    
    result = await db.fetch(query, current_user.hospital_id, patient_id, study_date, limit, skip)
    return result

@router.get("/pacs/studies/{study_instance_uid}", response_model=PACSStudy)
async def get_pacs_study(
    study_instance_uid: str,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get specific PACS study"""
    query = "SELECT * FROM pacs_studies WHERE study_instance_uid = $1 AND hospital_id = $2"
    result = await db.fetchrow(query, study_instance_uid, current_user.hospital_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Study not found")
    
    return result

@router.get("/reports", response_model=List[RadiologyReport])
async def get_radiology_reports(
    patient_id: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get radiology reports with filtering"""
    query = """
    SELECT * FROM radiology_reports
    WHERE hospital_id = $1
    AND ($2::text IS NULL OR patient_id = $2)
    AND ($3::text IS NULL OR report_status = $3)
    ORDER BY created_at DESC
    LIMIT $4 OFFSET $5
    """
    
    result = await db.fetch(query, current_user.hospital_id, patient_id, status, limit, skip)
    return result

@router.post("/reports", response_model=RadiologyReport)
async def create_radiology_report(
    report: RadiologyReportCreate,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Create a new radiology report"""
    query = """
    INSERT INTO radiology_reports (
        hospital_id, patient_id, patient_name, study_instance_uid,
        order_id, report_type, report_body, findings, impression,
        recommendations, radiologist_id
    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
    RETURNING *
    """
    
    result = await db.fetchrow(query,
        current_user.hospital_id, report.patient_id, report.patient_name,
        report.study_instance_uid, report.order_id, report.report_type,
        report.report_body, report.findings, report.impression,
        report.recommendations, current_user.id
    )
    
    return result

@router.put("/reports/{report_id}/sign")
async def sign_radiology_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Sign a radiology report"""
    # Check if user has permission to sign reports
    # This would check against the RBAC permissions
    
    query = """
    UPDATE radiology_reports SET
        report_status = 'SIGNED',
        verified_by = $1,
        verified_at = NOW(),
        updated_at = NOW()
    WHERE id = $2 AND hospital_id = $3
    RETURNING *
    """
    
    result = await db.fetchrow(query, current_user.id, report_id, current_user.hospital_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Report not found")
    
    # Log signature audit
    audit_query = """
    INSERT INTO signature_audit_log (
        hospital_id, signature_id, signature_hash, action,
        performed_by, ip_address, user_agent
    ) VALUES ($1, $2, $3, $4, $5, $6, $7)
    """
    
    await db.execute(audit_query,
        current_user.hospital_id, result.id, f"sig_{result.id}",
        "SIGNED", current_user.id, "127.0.0.1", "API"
    )
    
    return {"message": "Report signed successfully", "report": result}

@router.get("/stats/daily")
async def get_daily_stats(
    stats_date: date = Query(default_factory=date.today),
    current_user: User = Depends(get_current_user),
    db=Depends(get_db)
):
    """Get daily radiology statistics"""
    query = "SELECT * FROM storage_stats WHERE hospital_id = $1 AND date = $2"
    result = await db.fetchrow(query, current_user.hospital_id, stats_date)
    
    if not result:
        # Generate stats if not exists
        await db.execute("SELECT generate_daily_stats($1)", stats_date)
        result = await db.fetchrow(query, current_user.hospital_id, stats_date)
    
    return result