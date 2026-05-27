"""
Module kiểm tra chống chỉ định và trùng lặp thuốc.

1. Contraindication: Kiểm tra thuốc vs bệnh lý/dị ứng bệnh nhân
2. Duplicate therapy: Phát hiện kê >= 2 thuốc cùng nhóm
"""
from sqlalchemy.orm import Session
from ..models import Drug, Patient
import json


class ContraindicationChecker:
    """Kiểm tra chống chỉ định và trùng lặp thuốc."""

    # Mapping nhóm thuốc → các bệnh chống chỉ định
    CONTRAINDICATION_RULES = {
        "NSAID": ["loét dạ dày", "suy thận", "xuất huyết tiêu hóa", "hen suyễn do aspirin", "viêm dạ dày"],
        "Antidiabetic": ["suy thận nặng", "suy gan nặng", "nhiễm toan lactic", "đái tháo đường type 1"],
        "ACE Inhibitor": ["phù mạch", "mang thai", "hẹp động mạch thận hai bên"],
        "ARB": ["mang thai", "cho con bú", "suy thận nặng"],
        "Beta Blocker": ["hen suyễn", "block nhĩ thất", "nhịp tim chậm"],
        "Anticoagulant/Antiplatelet": ["xuất huyết hoạt động", "mang thai", "loét dạ dày hoạt động", "rối loạn đông máu nặng"],
        "Statin": ["suy gan hoạt động", "mang thai", "cho con bú"],
        "Opioid": ["suy hô hấp", "tắc ruột", "liệt ruột"],
        "Corticosteroid": ["nhiễm trùng toàn thân", "loét dạ dày hoạt động"],
        "Calcium Channel Blocker": ["suy tim nặng", "huyết áp thấp"],
        "Benzodiazepine": ["suy hô hấp", "nhược cơ nặng", "ngưng thở khi ngủ"],
    }

    # Mapping nhóm thuốc → các thuốc thuộc nhóm (để check duplicate)
    DRUG_CATEGORIES = {
        "NSAID": ["Aspirin", "Ibuprofen", "Diclofenac", "Naproxen", "Meloxicam", "Celecoxib", "Indomethacin", "Piroxicam", "Acetylsalicylic acid"],
        "PPI": ["Omeprazole", "Esomeprazole", "Lansoprazole", "Pantoprazole", "Rabeprazole"],
        "Statin": ["Atorvastatin", "Rosuvastatin", "Simvastatin", "Pravastatin"],
        "ACE Inhibitor": ["Enalapril", "Lisinopril", "Ramipril", "Captopril", "Perindopril"],
        "ARB": ["Losartan", "Valsartan", "Irbesartan", "Telmisartan"],
        "SSRI": ["Fluoxetine", "Sertraline", "Paroxetine", "Citalopram", "Escitalopram"],
        "Anticoagulant/Antiplatelet": ["Warfarin", "Heparin", "Rivaroxaban", "Apixaban", "Dabigatran", "Clopidogrel", "Acetylsalicylic acid"],
        "Opioid": ["Morphine", "Codeine", "Tramadol", "Oxycodone", "Fentanyl"],
        "Beta Blocker": ["Metoprolol", "Atenolol", "Propranolol", "Bisoprolol", "Carvedilol"],
        "Benzodiazepine": ["Diazepam", "Lorazepam", "Alprazolam", "Clonazepam", "Midazolam"],
        "Calcium Channel Blocker": ["Amlodipine", "Nifedipine", "Felodipine", "Diltiazem", "Verapamil"],
        "Antibiotic": ["Amoxicillin", "Ciprofloxacin", "Levofloxacin", "Azithromycin", "Clarithromycin", "Doxycycline", "Metronidazole", "Cephalexin", "Ceftriaxone", "Gentamicin", "Vancomycin", "Trimethoprim", "Clindamycin", "Rifampicin"],
        "Antidiabetic": ["Metformin", "Glimepiride", "Glipizide", "Glyburide", "Sitagliptin", "Pioglitazone", "Acarbose"],
    }

    def check_contraindications(self, drug_ids: list[int], patient_id: int, db: Session) -> list[dict]:
        """
        Kiểm tra chống chỉ định thuốc với bệnh lý bệnh nhân.

        Args:
            drug_ids: Danh sách ID thuốc
            patient_id: ID bệnh nhân
            db: Database session

        Returns:
            Danh sách cảnh báo chống chỉ định
        """
        alerts = []

        patient = db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            return alerts

        drugs = db.query(Drug).filter(Drug.id.in_(drug_ids)).all()

        # Parse bệnh lý và dị ứng của bệnh nhân
        patient_conditions = self._parse_json_field(patient.medical_conditions)
        patient_allergies = self._parse_json_field(patient.allergies)

        for drug in drugs:
            # 1. Kiểm tra dị ứng thuốc
            allergy_alert = self._check_allergy(drug, patient_allergies)
            if allergy_alert:
                alerts.append(allergy_alert)

            # 2. Kiểm tra chống chỉ định với bệnh lý
            contra_alerts = self._check_condition_contraindication(drug, patient_conditions)
            alerts.extend(contra_alerts)

            # 3. Kiểm tra chống chỉ định ghi trong CSDL thuốc
            db_contra_alerts = self._check_drug_contraindications(drug, patient_conditions)
            alerts.extend(db_contra_alerts)

            # 4. Kiểm tra suy thận/gan
            organ_alerts = self._check_organ_function(drug, patient)
            alerts.extend(organ_alerts)

        return alerts

    def check_duplicates(self, drug_ids: list[int], db: Session) -> list[dict]:
        """
        Phát hiện thuốc trùng lặp (cùng nhóm dược lý).

        Args:
            drug_ids: Danh sách ID thuốc
            db: Database session

        Returns:
            Danh sách cảnh báo trùng lặp
        """
        alerts = []
        drugs = db.query(Drug).filter(Drug.id.in_(drug_ids)).all()

        # Kiểm tra từng nhóm thuốc
        for category, category_drugs in self.DRUG_CATEGORIES.items():
            matching = []
            for drug in drugs:
                drug_name_lower = drug.name.lower()
                generic_lower = (drug.generic_name or "").lower()
                for cat_drug in category_drugs:
                    if cat_drug.lower() in drug_name_lower or cat_drug.lower() in generic_lower:
                        matching.append(drug)
                        break

            if len(matching) >= 2:
                drug_names = ", ".join([d.name for d in matching])
                alerts.append({
                    "alert_type": "duplicate",
                    "severity": "major",
                    "message": f"🔄 Trùng lặp thuốc nhóm {category}: {drug_names}. "
                               f"Không nên kê ≥2 thuốc cùng nhóm {category} cùng lúc.",
                    "suggestion": f"Chỉ giữ lại 1 thuốc nhóm {category}. "
                                  f"Việc dùng đồng thời tăng nguy cơ tác dụng phụ.",
                    "drug_names": drug_names,
                })

        return alerts

    def _check_allergy(self, drug: Drug, patient_allergies: list[str]) -> dict | None:
        """Kiểm tra dị ứng thuốc."""
        for allergy in patient_allergies:
            allergy_lower = allergy.lower().strip()
            if (allergy_lower in drug.name.lower() or
                allergy_lower in (drug.generic_name or "").lower() or
                allergy_lower in (drug.category or "").lower()):
                return {
                    "alert_type": "contraindication",
                    "severity": "critical",
                    "message": f"🚫 DỊ ỨNG: Bệnh nhân dị ứng với '{allergy}'. "
                               f"Thuốc {drug.name} CHỐNG CHỈ ĐỊNH TUYỆT ĐỐI.",
                    "suggestion": f"KHÔNG sử dụng {drug.name}. Chọn thuốc thay thế khác nhóm.",
                    "drug_names": drug.name,
                }
        return None

    def _check_condition_contraindication(self, drug: Drug, patient_conditions: list[str]) -> list[dict]:
        """Kiểm tra chống chỉ định dựa trên rules."""
        alerts = []
        drug_name_lower = drug.name.lower()
        generic_lower = (drug.generic_name or "").lower()
        category_lower = (drug.category or "").lower()

        for rule_category, contraindicated_conditions in self.CONTRAINDICATION_RULES.items():
            # Kiểm tra thuốc có thuộc nhóm trong rules không
            category_drugs = self.DRUG_CATEGORIES.get(rule_category, [])
            is_in_category = any(
                cd.lower() in drug_name_lower or cd.lower() in generic_lower
                for cd in category_drugs
            ) or rule_category.lower() in drug_name_lower or rule_category.lower() in category_lower

            if is_in_category:
                for condition in patient_conditions:
                    condition_lower = condition.lower().strip()
                    for contra in contraindicated_conditions:
                        if contra.lower() in condition_lower or condition_lower in contra.lower():
                            alerts.append({
                                "alert_type": "contraindication",
                                "severity": "critical",
                                "message": f"🚫 Chống chỉ định: {drug.name} ({rule_category}) "
                                           f"KHÔNG dùng cho bệnh nhân có '{condition}'.",
                                "suggestion": f"Chọn thuốc thay thế không thuộc nhóm {rule_category}.",
                                "drug_names": drug.name,
                            })
        return alerts

    def _check_drug_contraindications(self, drug: Drug, patient_conditions: list[str]) -> list[dict]:
        """Kiểm tra chống chỉ định ghi trong CSDL thuốc."""
        alerts = []
        drug_contras = self._parse_json_field(drug.contraindications)

        for condition in patient_conditions:
            condition_lower = condition.lower().strip()
            for contra in drug_contras:
                if condition_lower in contra.lower() or contra.lower() in condition_lower:
                    alerts.append({
                        "alert_type": "contraindication",
                        "severity": "major",
                        "message": f"⚠️ Chống chỉ định: {drug.name} - Bệnh nhân có '{condition}' "
                                   f"(thuốc chống chỉ định: {contra}).",
                        "suggestion": f"Cân nhắc thuốc thay thế hoặc theo dõi chặt chẽ.",
                        "drug_names": drug.name,
                    })
        return alerts

    def _check_organ_function(self, drug: Drug, patient: Patient) -> list[dict]:
        """Kiểm tra suy chức năng gan/thận."""
        alerts = []
        drug_name_lower = drug.name.lower()

        # Thuốc cần chú ý với suy thận
        renal_concern_drugs = ["metformin", "nsaid", "ibuprofen", "diclofenac",
                               "gentamicin", "vancomycin", "lithium", "digoxin"]

        if patient.kidney_function in ("moderate", "severe"):
            for concern in renal_concern_drugs:
                if concern in drug_name_lower or concern in (drug.generic_name or "").lower():
                    alerts.append({
                        "alert_type": "contraindication",
                        "severity": "critical" if patient.kidney_function == "severe" else "major",
                        "message": f"🔴 {drug.name} cần thận trọng/chống chỉ định ở bệnh nhân "
                                   f"suy thận {patient.kidney_function}.",
                        "suggestion": "Giảm liều hoặc chọn thuốc thay thế an toàn hơn cho thận.",
                        "drug_names": drug.name,
                    })
                    break

        return alerts

    def _parse_json_field(self, field_value: str | None) -> list[str]:
        """Parse JSON string field thành list."""
        if not field_value:
            return []
        try:
            result = json.loads(field_value)
            if isinstance(result, list):
                return result
        except (json.JSONDecodeError, TypeError):
            # Nếu không phải JSON, split by comma
            return [s.strip() for s in field_value.split(",") if s.strip()]
        return []
