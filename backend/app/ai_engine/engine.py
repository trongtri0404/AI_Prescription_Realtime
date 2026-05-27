"""
AI Engine chính - Orchestrator điều phối các module kiểm tra.
Đây là entry point cho toàn bộ quy trình kiểm tra đơn thuốc.
"""
from sqlalchemy.orm import Session
from .ddi_checker import DDIChecker
from .dosage_checker import DosageChecker
from .contraindication_checker import ContraindicationChecker
from ..models import Alert, Prescription
import time


class AIEngine:
    """
    Engine AI chính - Điều phối tất cả module kiểm tra.

    Pipeline:
    1. DDI Check → Kiểm tra tương tác thuốc
    2. Dosage Check → Kiểm tra liều lượng
    3. Contraindication Check → Kiểm tra chống chỉ định
    4. Duplicate Check → Kiểm tra trùng lặp
    5. Aggregate → Tổng hợp và xếp hạng cảnh báo
    """

    def __init__(self):
        self.ddi_checker = DDIChecker()
        self.dosage_checker = DosageChecker()
        self.contraindication_checker = ContraindicationChecker()

    def analyze_prescription(
        self,
        patient_id: int,
        items: list[dict],
        db: Session,
        prescription_id: int | None = None
    ) -> dict:
        """
        Phân tích toàn bộ đơn thuốc.

        Args:
            patient_id: ID bệnh nhân
            items: Danh sách thuốc [{drug_id, dosage, frequency, ...}]
            db: Database session
            prescription_id: ID đơn thuốc (nếu đã lưu)

        Returns:
            {alerts: [...], total_alerts: int, has_critical: bool, response_time_ms: float}
        """
        start_time = time.time()
        all_alerts = []

        drug_ids = [item["drug_id"] for item in items]

        # 1. Kiểm tra DDI (tương tác thuốc)
        ddi_alerts = self.ddi_checker.check_interactions(drug_ids, db)
        all_alerts.extend(ddi_alerts)

        # 2. Kiểm tra liều lượng từng thuốc
        for item in items:
            dosage_alerts = self.dosage_checker.check_dosage(
                drug_id=item["drug_id"],
                dosage=item["dosage"],
                patient_id=patient_id,
                db=db
            )
            all_alerts.extend(dosage_alerts)

        # 3. Kiểm tra chống chỉ định
        contra_alerts = self.contraindication_checker.check_contraindications(
            drug_ids, patient_id, db
        )
        all_alerts.extend(contra_alerts)

        # 4. Kiểm tra trùng lặp thuốc
        duplicate_alerts = self.contraindication_checker.check_duplicates(drug_ids, db)
        all_alerts.extend(duplicate_alerts)

        # 5. Xếp hạng severity
        severity_order = {"critical": 0, "major": 1, "moderate": 2, "minor": 3}
        all_alerts.sort(key=lambda a: severity_order.get(a.get("severity", "minor"), 3))

        # 6. Loại bỏ trùng lặp cảnh báo
        seen = set()
        unique_alerts = []
        for alert in all_alerts:
            key = (alert["alert_type"], alert["message"][:80])
            if key not in seen:
                seen.add(key)
                unique_alerts.append(alert)

        # 7. Lưu cảnh báo vào DB nếu có prescription_id
        if prescription_id:
            self._save_alerts(prescription_id, unique_alerts, db)

        response_time = (time.time() - start_time) * 1000  # ms

        has_critical = any(a["severity"] == "critical" for a in unique_alerts)

        return {
            "alerts": unique_alerts,
            "total_alerts": len(unique_alerts),
            "has_critical": has_critical,
            "response_time_ms": round(response_time, 2),
        }

    def _save_alerts(self, prescription_id: int, alerts: list[dict], db: Session):
        """Lưu cảnh báo vào database."""
        # Xóa cảnh báo cũ
        db.query(Alert).filter(Alert.prescription_id == prescription_id).delete()

        for alert_data in alerts:
            alert = Alert(
                prescription_id=prescription_id,
                alert_type=alert_data["alert_type"],
                severity=alert_data["severity"],
                message=alert_data["message"],
                suggestion=alert_data.get("suggestion"),
                drug_names=alert_data.get("drug_names"),
            )
            db.add(alert)

        db.commit()


# Singleton instance
ai_engine = AIEngine()
