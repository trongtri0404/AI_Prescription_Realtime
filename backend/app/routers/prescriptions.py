"""Router kê đơn thuốc + AI checking."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func

from ..database import get_db
from ..models import Prescription, PrescriptionItem, Alert, Patient, Drug, User, DrugInteraction
from ..schemas import (
    PrescriptionCreate, PrescriptionResponse, PrescriptionItemCreate,
    AICheckRequest, AICheckResult, AlertResponse, AlertOverride, DashboardStats,
)
from ..ai_engine.engine import ai_engine
from .auth import get_current_user

router = APIRouter(prefix="/api", tags=["Prescriptions"])


# ==================== PRESCRIPTIONS ====================

@router.post("/prescriptions", response_model=PrescriptionResponse)
def create_prescription(
    data: PrescriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Tạo đơn thuốc mới + tự động chạy AI check."""
    # Kiểm tra bệnh nhân tồn tại
    patient = db.query(Patient).filter(Patient.id == data.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Không tìm thấy bệnh nhân")

    # Tạo đơn thuốc
    prescription = Prescription(
        patient_id=data.patient_id,
        doctor_id=current_user.id,
        diagnosis=data.diagnosis,
        notes=data.notes,
        status="draft",
    )
    db.add(prescription)
    db.flush()

    # Thêm từng thuốc
    for item_data in data.items:
        drug = db.query(Drug).filter(Drug.id == item_data.drug_id).first()
        if not drug:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy thuốc ID {item_data.drug_id}")

        item = PrescriptionItem(
            prescription_id=prescription.id,
            drug_id=item_data.drug_id,
            dosage=item_data.dosage,
            frequency=item_data.frequency,
            duration_days=item_data.duration_days,
            instructions=item_data.instructions,
        )
        db.add(item)

    db.flush()

    # Chạy AI kiểm tra
    if data.items:
        items_dict = [{"drug_id": i.drug_id, "dosage": i.dosage} for i in data.items]
        ai_engine.analyze_prescription(
            patient_id=data.patient_id,
            items=items_dict,
            db=db,
            prescription_id=prescription.id,
        )

    db.commit()

    # Load relationships
    result = db.query(Prescription).options(
        joinedload(Prescription.items).joinedload(PrescriptionItem.drug),
        joinedload(Prescription.alerts),
        joinedload(Prescription.patient),
    ).filter(Prescription.id == prescription.id).first()

    return result


@router.get("/prescriptions", response_model=list[PrescriptionResponse])
def get_prescriptions(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """Lấy danh sách đơn thuốc."""
    return db.query(Prescription).options(
        joinedload(Prescription.items).joinedload(PrescriptionItem.drug),
        joinedload(Prescription.alerts),
        joinedload(Prescription.patient),
    ).order_by(Prescription.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/prescriptions/{prescription_id}", response_model=PrescriptionResponse)
def get_prescription(prescription_id: int, db: Session = Depends(get_db)):
    """Lấy chi tiết đơn thuốc."""
    prescription = db.query(Prescription).options(
        joinedload(Prescription.items).joinedload(PrescriptionItem.drug),
        joinedload(Prescription.alerts),
        joinedload(Prescription.patient),
    ).filter(Prescription.id == prescription_id).first()

    if not prescription:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    return prescription


@router.put("/prescriptions/{prescription_id}/confirm")
def confirm_prescription(prescription_id: int, db: Session = Depends(get_db)):
    """Xác nhận đơn thuốc."""
    prescription = db.query(Prescription).filter(Prescription.id == prescription_id).first()
    if not prescription:
        raise HTTPException(status_code=404, detail="Không tìm thấy đơn thuốc")
    prescription.status = "confirmed"
    db.commit()
    return {"message": "Đã xác nhận đơn thuốc"}


# ==================== AI CHECK ====================

@router.post("/ai/check", response_model=AICheckResult)
def ai_check_prescription(
    data: AICheckRequest,
    db: Session = Depends(get_db),
):
    """
    API kiểm tra real-time - Gọi khi bác sĩ thêm/sửa thuốc trong đơn.
    Không lưu vào DB, chỉ trả kết quả.
    """
    items_dict = [{"drug_id": i.drug_id, "dosage": i.dosage} for i in data.items]
    result = ai_engine.analyze_prescription(
        patient_id=data.patient_id,
        items=items_dict,
        db=db,
    )
    return AICheckResult(
        alerts=result["alerts"],
        total_alerts=result["total_alerts"],
        has_critical=result["has_critical"],
    )


# ==================== ALERTS ====================

@router.get("/alerts", response_model=list[AlertResponse])
def get_alerts(
    severity: str = None,
    alert_type: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """Lấy danh sách cảnh báo."""
    query = db.query(Alert)
    if severity:
        query = query.filter(Alert.severity == severity)
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)
    return query.order_by(Alert.created_at.desc()).offset(skip).limit(limit).all()


@router.put("/alerts/{alert_id}/override")
def override_alert(alert_id: int, data: AlertOverride, db: Session = Depends(get_db)):
    """Bác sĩ bỏ qua cảnh báo (với lý do)."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Không tìm thấy cảnh báo")
    alert.is_overridden = True
    alert.override_reason = data.override_reason
    db.commit()
    return {"message": "Đã ghi nhận bỏ qua cảnh báo"}


# ==================== DASHBOARD ====================

@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Lấy thống kê cho dashboard."""
    total_prescriptions = db.query(Prescription).count()
    total_alerts = db.query(Alert).count()
    critical_alerts = db.query(Alert).filter(Alert.severity == "critical").count()
    total_patients = db.query(Patient).count()
    total_drugs = db.query(Drug).count()

    # Alerts by type
    type_counts = db.query(Alert.alert_type, func.count(Alert.id)).group_by(Alert.alert_type).all()
    alerts_by_type = {t: c for t, c in type_counts}

    # Alerts by severity
    sev_counts = db.query(Alert.severity, func.count(Alert.id)).group_by(Alert.severity).all()
    alerts_by_severity = {s: c for s, c in sev_counts}

    # Recent alerts
    recent = db.query(Alert).order_by(Alert.created_at.desc()).limit(10).all()

    return DashboardStats(
        total_prescriptions=total_prescriptions,
        total_alerts=total_alerts,
        critical_alerts=critical_alerts,
        total_patients=total_patients,
        total_drugs=total_drugs,
        alerts_by_type=alerts_by_type,
        alerts_by_severity=alerts_by_severity,
        recent_alerts=recent,
    )
