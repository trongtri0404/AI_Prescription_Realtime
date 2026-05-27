from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ========== USER ==========
class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "doctor"
    email: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    email: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ========== PATIENT ==========
class PatientCreate(BaseModel):
    name: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    allergies: Optional[str] = "[]"
    medical_conditions: Optional[str] = "[]"
    kidney_function: Optional[str] = "normal"
    liver_function: Optional[str] = "normal"

class PatientResponse(BaseModel):
    id: int
    name: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    allergies: Optional[str] = None
    medical_conditions: Optional[str] = None
    kidney_function: Optional[str] = None
    liver_function: Optional[str] = None

    class Config:
        from_attributes = True


# ========== DRUG ==========
class DrugCreate(BaseModel):
    name: str
    generic_name: Optional[str] = None
    category: Optional[str] = None
    dosage_form: Optional[str] = None
    standard_dose_min: Optional[float] = None
    standard_dose_max: Optional[float] = None
    unit: Optional[str] = "mg"
    frequency: Optional[str] = None
    contraindications: Optional[str] = "[]"
    side_effects: Optional[str] = ""
    description: Optional[str] = ""

class DrugResponse(BaseModel):
    id: int
    name: str
    generic_name: Optional[str] = None
    category: Optional[str] = None
    dosage_form: Optional[str] = None
    standard_dose_min: Optional[float] = None
    standard_dose_max: Optional[float] = None
    unit: Optional[str] = None
    frequency: Optional[str] = None
    contraindications: Optional[str] = None
    description: Optional[str] = None

    class Config:
        from_attributes = True


# ========== DRUG INTERACTION ==========
class DrugInteractionResponse(BaseModel):
    id: int
    drug_a_id: int
    drug_b_id: int
    severity: str
    description: Optional[str] = None
    mechanism: Optional[str] = None
    management: Optional[str] = None

    class Config:
        from_attributes = True


# ========== PRESCRIPTION ==========
class PrescriptionItemCreate(BaseModel):
    drug_id: int
    dosage: float
    frequency: str
    duration_days: int = 7
    instructions: Optional[str] = ""

class PrescriptionItemResponse(BaseModel):
    id: int
    drug_id: int
    dosage: float
    frequency: str
    duration_days: int
    instructions: Optional[str] = None
    drug: Optional[DrugResponse] = None

    class Config:
        from_attributes = True

class PrescriptionCreate(BaseModel):
    patient_id: int
    diagnosis: Optional[str] = None
    notes: Optional[str] = None
    items: list[PrescriptionItemCreate] = []

class PrescriptionResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    diagnosis: Optional[str] = None
    notes: Optional[str] = None
    status: str
    created_at: datetime
    items: list[PrescriptionItemResponse] = []
    alerts: list["AlertResponse"] = []
    patient: Optional[PatientResponse] = None

    class Config:
        from_attributes = True


# ========== ALERT ==========
class AlertResponse(BaseModel):
    id: int
    prescription_id: int
    alert_type: str
    severity: str
    message: str
    suggestion: Optional[str] = None
    drug_names: Optional[str] = None
    is_overridden: bool
    override_reason: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AlertOverride(BaseModel):
    override_reason: str


# ========== AI CHECK REQUEST ==========
class AICheckRequest(BaseModel):
    patient_id: int
    items: list[PrescriptionItemCreate]

class AICheckResult(BaseModel):
    alerts: list[dict]
    total_alerts: int
    has_critical: bool


# ========== STATS ==========
class DashboardStats(BaseModel):
    total_prescriptions: int
    total_alerts: int
    critical_alerts: int
    total_patients: int
    total_drugs: int
    alerts_by_type: dict
    alerts_by_severity: dict
    recent_alerts: list[AlertResponse]
