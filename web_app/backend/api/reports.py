from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models.models import User, Report
from services.auth_service import get_current_user
from services.report_service import ReportService
from schemas.report import ReportRequest, ReportResponse, ReportDataResponse
import json
import os

router = APIRouter(prefix="/api/reports", tags=["reports"])

@router.post("/generate", response_model=ReportResponse)
def generate_report(req: ReportRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        report = ReportService.create_report(
            db, 
            current_user, 
            req.period, 
            req.start_date, 
            req.end_date, 
            req.include_ai_reflection,
            req.source
        )
        return ReportResponse(
            id=report.id,
            report_type=report.report_type,
            start_date=report.start_date,
            end_date=report.end_date,
            generated_at=report.generated_at,
            has_pdf=report.file_path is not None
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to generate report")

@router.get("", response_model=List[ReportResponse])
def get_reports(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    reports = db.query(Report).filter(Report.user_id == current_user.id).order_by(Report.created_at.desc()).all()
    return [
        ReportResponse(
            id=r.id,
            report_type=r.report_type,
            start_date=r.start_date,
            end_date=r.end_date,
            generated_at=r.generated_at,
            has_pdf=r.file_path is not None
        ) for r in reports
    ]

@router.get("/{report_id}", response_model=ReportDataResponse)
def get_report(report_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    return ReportDataResponse(
        id=report.id,
        report_type=report.report_type,
        start_date=report.start_date,
        end_date=report.end_date,
        generated_at=report.generated_at,
        has_pdf=report.file_path is not None,
        metadata_json=json.loads(report.metadata_json) if report.metadata_json else {}
    )

@router.get("/{report_id}/download")
def download_report(report_id: int, format: str = "pdf", db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    if format == "json":
        return json.loads(report.metadata_json) if report.metadata_json else {}
        
    if format == "pdf":
        if not report.file_path or not os.path.exists(report.file_path):
            raise HTTPException(status_code=404, detail="PDF not available for this report")
        return FileResponse(
            path=report.file_path, 
            filename=f"MindWatch_Report_{report.report_type}.pdf",
            media_type="application/pdf"
        )
        
    raise HTTPException(status_code=400, detail="Invalid format")

@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    report = db.query(Report).filter(Report.id == report_id, Report.user_id == current_user.id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    # Delete PDF file if exists
    if report.file_path and os.path.exists(report.file_path):
        try:
            os.remove(report.file_path)
        except:
            pass
            
    db.delete(report)
    db.commit()
    return None
