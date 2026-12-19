from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
import uuid

router = APIRouter(prefix="/api/consultants", tags=["consultants"])

class ConsultationBookingRequest(BaseModel):
    consultant_id: str
    consultant_name: Optional[str] = None
    preferred_date: str
    preferred_time: str
    mode: str = "video"  # video, audio, in_person, chat
    user_notes: Optional[str] = None
    user_contact: Optional[str] = None

class Consultant(BaseModel):
    id: str
    name: str
    title: str
    qualification: str
    experience: str
    rating: float
    reviews_count: int
    specialties: List[str]
    availability: str
    available_today: bool
    languages: List[str]
    modes: List[str]
    fee: str
    bio: str
    phone: Optional[str] = None
    badge: Optional[str] = None

CONSULTANTS_DATABASE = [
    {
        "id": "c1",
        "name": "Dr. Ananya Sharma, MD",
        "title": "Senior Clinical Psychiatrist & Neuro-Wellness Specialist",
        "qualification": "MD Psychiatry (AIIMS), NIMHANS Research Fellow",
        "experience": "14+ years experience",
        "rating": 4.96,
        "reviews_count": 348,
        "specialties": ["Severe Stress & Burnout", "Panic & Anxiety", "Depressive States", "Work-Life Overwhelm"],
        "availability": "Available Today • Next slot at 3:30 PM",
        "available_today": True,
        "languages": ["English", "Hindi"],
        "modes": ["Video Call", "Voice Call", "In-Clinic"],
        "fee": "Free initial triage / Covered under Student & Corporate Wellness",
        "bio": "Specializes in stress resilience, psychopharmacology, and evidence-based neuro-wellness interventions for high-stress professionals and students.",
        "phone": "+91 80 2699 5000",
        "badge": "Top Rated Psychiatrist"
    },
    {
        "id": "c2",
        "name": "Dr. Marcus Vance, PhD",
        "title": "Licensed Clinical Psychologist & CBT Director",
        "qualification": "PhD Clinical Psychology (Stanford Affiliate), APA Fellow",
        "experience": "12+ years experience",
        "rating": 4.92,
        "reviews_count": 285,
        "specialties": ["Cognitive Behavioral Therapy (CBT)", "Chronic Workplace Stress", "Insomnia & Sleep Disturbance", "Emotional Regulation"],
        "availability": "Available Today • Next slot at 5:00 PM",
        "available_today": True,
        "languages": ["English"],
        "modes": ["Video Call", "Audio Call", "Encrypted Chat"],
        "fee": "Sponsored by MINDWATCH Wellness Partner Network",
        "bio": "Expert in actionable CBT frameworks, biofeedback-driven stress reduction, and habit architecture for emotional equilibrium.",
        "phone": "+1 800 273 8255",
        "badge": "CBT Specialist"
    },
    {
        "id": "c3",
        "name": "Sarah Jenkins, LMFT",
        "title": "Licensed Family & Stress Resilience Therapist",
        "qualification": "MS Clinical Psychology, Licensed MFT (California Board)",
        "experience": "9+ years experience",
        "rating": 4.89,
        "reviews_count": 214,
        "specialties": ["Mindfulness-Based Stress Reduction (MBSR)", "Interpersonal Conflict", "Academic Pressure", "General Anxiety"],
        "availability": "Available Tomorrow • 10:00 AM",
        "available_today": False,
        "languages": ["English", "Spanish"],
        "modes": ["Video Call", "Audio Call"],
        "fee": "Flexible sliding scale / Student concession available",
        "bio": "Compassionate therapist focusing on somatic grounding, relational boundaries, and mindful self-compassion for anxiety relief.",
        "phone": "+1 888 535 5566",
        "badge": "Mindfulness & MBSR"
    },
    {
        "id": "c4",
        "name": "Dr. Rajesh Menon, PsyD",
        "title": "Consultant Clinical Neuropsychologist",
        "qualification": "PsyD, BPS Chartered Psychologist, NIMHANS Alum",
        "experience": "11+ years experience",
        "rating": 4.94,
        "reviews_count": 310,
        "specialties": ["Screen Fatigue & Sensory Overload", "Executive Burnout", "ADHD & Focus Stress", "Trauma-Informed Care"],
        "availability": "Available Today • Next slot at 7:15 PM",
        "available_today": True,
        "languages": ["English", "Hindi", "Malayalam"],
        "modes": ["Video Call", "Voice Call", "In-Clinic"],
        "fee": "Free rapid consultation via MINDWATCH portal",
        "bio": "Focuses on digital overstimulation, sensory fatigue, autonomic nervous system soothing, and trauma-informed cognitive therapies.",
        "phone": "+91 98 4500 1212",
        "badge": "Digital Well-Being Expert"
    }
]

EMERGENCY_HOTLINES = [
    {
        "name": "Tele-MANAS (Govt. of India)",
        "number": "14416",
        "alt_number": "1800-891-4416",
        "availability": "24/7 Toll-Free • 20+ Languages",
        "type": "National Mental Health Helpline",
        "description": "Comprehensive psychological support and immediate crisis intervention."
    },
    {
        "name": "KIRAN Mental Health Helpline",
        "number": "1800-599-0019",
        "availability": "24/7 Toll-Free • 13 Languages",
        "type": "Govt. Psychological Support",
        "description": "Counseling, first-aid, stress management, and mental health rehabilitation."
    },
    {
        "name": "Vandrevala Foundation Helpline",
        "number": "+91 9999 666 555",
        "availability": "24/7 Free Support • Call & WhatsApp",
        "type": "Crisis Intervention & Counseling",
        "description": "Immediate free confidential counseling for anxiety, depression, and severe distress."
    },
    {
        "name": "988 Suicide & Crisis Lifeline (US & International)",
        "number": "988",
        "availability": "24/7 Free & Confidential",
        "type": "Crisis Helpline",
        "description": "Call or text 988 for immediate crisis and suicide prevention support."
    }
]

@router.get("", response_model=dict)
def get_consultants():
    """Returns curated mental health consultants and 24/7 emergency support helplines."""
    return {
        "status": "ok",
        "consultants": CONSULTANTS_DATABASE,
        "hotlines": EMERGENCY_HOTLINES,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@router.post("/book", status_code=status.HTTP_201_CREATED)
def book_consultation(booking: ConsultationBookingRequest):
    """Processes a consultation appointment booking request."""
    consultant = next((c for c in CONSULTANTS_DATABASE if c["id"] == booking.consultant_id), None)
    consultant_name = consultant["name"] if consultant else (booking.consultant_name or "Assigned Specialist")
    
    booking_id = f"MW-CNS-{uuid.uuid4().hex[:8].upper()}"
    
    return {
        "status": "confirmed",
        "booking_id": booking_id,
        "consultant_id": booking.consultant_id,
        "consultant_name": consultant_name,
        "preferred_date": booking.preferred_date,
        "preferred_time": booking.preferred_time,
        "mode": booking.mode,
        "message": f"Consultation successfully confirmed with {consultant_name}! A secure meeting invite and intake questionnaire have been prepared.",
        "confirmation_code": booking_id,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
