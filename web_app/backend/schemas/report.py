from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime

class ReportRequest(BaseModel):
    period: str  # '7d', '30d', '90d', 'custom'
    start_date: Optional[str] = None # ISO format if custom
    end_date: Optional[str] = None # ISO format if custom
    include_ai_reflection: bool = False
    source: str = "all"

class ReportResponse(BaseModel):
    id: int
    report_type: str
    start_date: datetime
    end_date: datetime
    generated_at: datetime
    has_pdf: bool
    
    model_config = ConfigDict(from_attributes=True)

class ReportDataResponse(ReportResponse):
    metadata_json: Dict[str, Any]
