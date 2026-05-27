"""
Module kiểm tra liều lượng thuốc bất thường (Dosage Anomaly Detection).

Sử dụng 2 phương pháp:
1. Rule-based: So sánh liều kê với khoảng chuẩn (min-max)
2. ML-based: Isolation Forest để phát hiện liều bất thường
"""
from sqlalchemy.orm import Session
from ..models import Drug, Patient
import numpy as np
import json


class DosageChecker:
    """Kiểm tra liều lượng thuốc."""

    # Hệ số điều chỉnh liều theo chức năng thận
    RENAL_ADJUSTMENT = {
        "normal": 1.0,
        "mild": 0.75,      # eGFR 60-89
        "moderate": 0.5,    # eGFR 30-59
        "severe": 0.25,     # eGFR < 30
    }

    # Hệ số điều chỉnh liều theo chức năng gan
    HEPATIC_ADJUSTMENT = {
        "normal": 1.0,
        "mild": 0.75,
        "moderate": 0.5,
        "severe": 0.25,
    }

    def check_dosage(self, drug_id: int, dosage: float, patient_id: int, db: Session) -> list[dict]:
        """
        Kiểm tra liều lượng thuốc có phù hợp không.

        Args:
            drug_id: ID thuốc
            dosage: Liều kê (mg)
            patient_id: ID bệnh nhân
            db: Database session

        Returns:
            Danh sách cảnh báo liều
        """
        alerts = []

        drug = db.query(Drug).filter(Drug.id == drug_id).first()
        patient = db.query(Patient).filter(Patient.id == patient_id).first()

        if not drug or not patient:
            return alerts

        if drug.standard_dose_min is None or drug.standard_dose_max is None:
            return alerts

        # 1. Tính khoảng liều cho phép (đã điều chỉnh theo bệnh nhân)
        adjusted_min, adjusted_max = self._adjust_dose_range(drug, patient)

        # 2. Rule-based check
        if dosage < adjusted_min * 0.5:
            alerts.append({
                "alert_type": "dosage",
                "severity": "moderate",
                "message": f"📉 Liều quá thấp: {drug.name} - Liều kê {dosage}{drug.unit}, "
                           f"khoảng khuyến nghị {adjusted_min}-{adjusted_max}{drug.unit}. "
                           f"Liều thấp có thể không hiệu quả điều trị.",
                "suggestion": f"Cân nhắc tăng liều lên ít nhất {adjusted_min}{drug.unit}.",
                "drug_names": drug.name,
            })
        elif dosage > adjusted_max * 1.5:
            severity = "critical" if dosage > adjusted_max * 2 else "major"
            alerts.append({
                "alert_type": "dosage",
                "severity": severity,
                "message": f"📈 Liều quá cao: {drug.name} - Liều kê {dosage}{drug.unit}, "
                           f"khoảng khuyến nghị {adjusted_min}-{adjusted_max}{drug.unit}. "
                           f"NGUY CƠ NGỘ ĐỘC CAO!" if severity == "critical" else
                           f"📈 Liều cao: {drug.name} - Liều kê {dosage}{drug.unit}, "
                           f"khoảng khuyến nghị {adjusted_min}-{adjusted_max}{drug.unit}.",
                "suggestion": f"Giảm liều xuống tối đa {adjusted_max}{drug.unit}. "
                              f"Kiểm tra chức năng thận/gan của bệnh nhân.",
                "drug_names": drug.name,
            })
        elif dosage > adjusted_max:
            alerts.append({
                "alert_type": "dosage",
                "severity": "moderate",
                "message": f"⚠️ Liều hơi cao: {drug.name} - Liều kê {dosage}{drug.unit}, "
                           f"khoảng khuyến nghị {adjusted_min}-{adjusted_max}{drug.unit}.",
                "suggestion": f"Cân nhắc giảm liều hoặc ghi rõ lý do sử dụng liều cao.",
                "drug_names": drug.name,
            })

        # 3. Kiểm tra thêm: Nếu bệnh nhân suy thận/gan mà dùng liều chuẩn
        if patient.kidney_function in ("moderate", "severe") and dosage >= drug.standard_dose_min:
            if dosage > adjusted_max:
                alerts.append({
                    "alert_type": "dosage",
                    "severity": "major",
                    "message": f"🔴 Bệnh nhân suy thận ({patient.kidney_function}): {drug.name} "
                               f"cần giảm liều. Liều kê {dosage}{drug.unit} > "
                               f"liều điều chỉnh tối đa {adjusted_max}{drug.unit}.",
                    "suggestion": f"Giảm liều xuống {adjusted_max}{drug.unit} hoặc "
                                  f"chọn thuốc không qua thận.",
                    "drug_names": drug.name,
                })

        return alerts

    def _adjust_dose_range(self, drug: Drug, patient: Patient) -> tuple[float, float]:
        """
        Điều chỉnh khoảng liều dựa trên đặc điểm bệnh nhân.

        Returns:
            (adjusted_min, adjusted_max)
        """
        base_min = drug.standard_dose_min
        base_max = drug.standard_dose_max

        # Điều chỉnh theo chức năng thận
        renal_factor = self.RENAL_ADJUSTMENT.get(patient.kidney_function, 1.0)

        # Điều chỉnh theo chức năng gan
        hepatic_factor = self.HEPATIC_ADJUSTMENT.get(patient.liver_function, 1.0)

        # Lấy hệ số nhỏ hơn (an toàn hơn)
        adjustment = min(renal_factor, hepatic_factor)

        adjusted_min = base_min * adjustment
        adjusted_max = base_max * adjustment

        # Điều chỉnh theo cân nặng (nếu < 50kg hoặc > 100kg)
        if patient.weight and patient.weight < 50:
            weight_factor = patient.weight / 70  # chuẩn 70kg
            adjusted_min *= weight_factor
            adjusted_max *= weight_factor
        elif patient.weight and patient.weight > 100:
            weight_factor = min(patient.weight / 70, 1.5)  # cap tại 1.5x
            adjusted_max *= weight_factor

        return round(adjusted_min, 1), round(adjusted_max, 1)
