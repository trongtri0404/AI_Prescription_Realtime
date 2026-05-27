"""
Module kiểm tra tương tác thuốc (Drug-Drug Interaction - DDI).

Sử dụng 2 phương pháp:
1. Rule-based: Tra cứu trực tiếp trong CSDL tương tác thuốc
2. ML-based: Dùng model ML để dự đoán tương tác chưa biết (similarity-based)
"""
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from ..models import Drug, DrugInteraction
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import json


class DDIChecker:
    """Kiểm tra tương tác thuốc (Drug-Drug Interaction)."""

    def __init__(self):
        self.vectorizer = TfidfVectorizer(max_features=500)
        self._model_trained = False

    def check_interactions(self, drug_ids: list[int], db: Session) -> list[dict]:
        """
        Kiểm tra tương tác giữa tất cả các cặp thuốc trong đơn.

        Args:
            drug_ids: Danh sách ID thuốc trong đơn
            db: Database session

        Returns:
            Danh sách cảnh báo tương tác thuốc
        """
        alerts = []

        # Lấy thông tin tất cả thuốc
        drugs = db.query(Drug).filter(Drug.id.in_(drug_ids)).all()
        drug_map = {d.id: d for d in drugs}

        # Kiểm tra từng cặp thuốc
        for i in range(len(drug_ids)):
            for j in range(i + 1, len(drug_ids)):
                drug_a_id = drug_ids[i]
                drug_b_id = drug_ids[j]

                # 1. Rule-based: Tra cứu trong CSDL
                interaction = self._lookup_interaction(drug_a_id, drug_b_id, db)

                if interaction:
                    drug_a_name = drug_map.get(drug_a_id, None)
                    drug_b_name = drug_map.get(drug_b_id, None)
                    a_name = drug_a_name.name if drug_a_name else f"Drug #{drug_a_id}"
                    b_name = drug_b_name.name if drug_b_name else f"Drug #{drug_b_id}"

                    alerts.append({
                        "alert_type": "ddi",
                        "severity": self._map_severity(interaction.severity),
                        "message": f"⚠️ Tương tác thuốc: {a_name} + {b_name}. {interaction.description}",
                        "suggestion": interaction.management or f"Cân nhắc thay thế một trong hai thuốc hoặc điều chỉnh liều.",
                        "drug_names": f"{a_name}, {b_name}",
                        "details": {
                            "mechanism": interaction.mechanism,
                            "severity_raw": interaction.severity,
                        }
                    })

                # 2. ML-based: Kiểm tra similarity nếu không tìm thấy trong CSDL
                elif drug_a_id in drug_map and drug_b_id in drug_map:
                    ml_result = self._ml_predict_interaction(
                        drug_map[drug_a_id], drug_map[drug_b_id], db
                    )
                    if ml_result:
                        alerts.append(ml_result)

        return alerts

    def _lookup_interaction(self, drug_a_id: int, drug_b_id: int, db: Session):
        """Tra cứu tương tác trong CSDL."""
        return db.query(DrugInteraction).filter(
            or_(
                and_(
                    DrugInteraction.drug_a_id == drug_a_id,
                    DrugInteraction.drug_b_id == drug_b_id
                ),
                and_(
                    DrugInteraction.drug_a_id == drug_b_id,
                    DrugInteraction.drug_b_id == drug_a_id
                )
            )
        ).first()

    def _ml_predict_interaction(self, drug_a: Drug, drug_b: Drug, db: Session) -> dict | None:
        """
        Dùng ML (TF-IDF + Cosine Similarity) để dự đoán tương tác potential.
        So sánh profile thuốc với các thuốc đã biết có tương tác.
        """
        try:
            # Tạo text profile cho mỗi thuốc
            profile_a = self._build_drug_profile(drug_a)
            profile_b = self._build_drug_profile(drug_b)

            # Lấy tất cả thuốc có tương tác đã biết
            known_interactions = db.query(DrugInteraction).all()
            if not known_interactions:
                return None

            # Tìm thuốc tương tự drug_a có tương tác với thuốc tương tự drug_b
            involved_drug_ids = set()
            for inter in known_interactions:
                involved_drug_ids.add(inter.drug_a_id)
                involved_drug_ids.add(inter.drug_b_id)

            involved_drugs = db.query(Drug).filter(Drug.id.in_(involved_drug_ids)).all()
            if len(involved_drugs) < 2:
                return None

            profiles = [self._build_drug_profile(d) for d in involved_drugs]
            profiles.extend([profile_a, profile_b])

            # TF-IDF vectorization
            tfidf_matrix = self.vectorizer.fit_transform(profiles)
            n = len(involved_drugs)

            # Cosine similarity của drug_a và drug_b với các thuốc đã biết
            sim_a = cosine_similarity(tfidf_matrix[n:n+1], tfidf_matrix[:n])[0]
            sim_b = cosine_similarity(tfidf_matrix[n+1:n+2], tfidf_matrix[:n])[0]

            # BẢN VÁ LỖI LOGIC: Kiểm tra chéo theo đúng CẶP thuốc thay vì kiểm tra đơn lẻ
            # Tạo bản đồ ánh xạ ID thuốc với vị trí index trong ma trận
            drug_index_map = {drug.id: idx for idx, drug in enumerate(involved_drugs)}
            
            max_confidence = 0
            # Quét qua từng cặp tương tác đã biết (Tiền án tiền sự)
            for inter in known_interactions:
                if inter.drug_a_id not in drug_index_map or inter.drug_b_id not in drug_index_map:
                    continue
                    
                idx_1 = drug_index_map[inter.drug_a_id]
                idx_2 = drug_index_map[inter.drug_b_id]
                
                # Trường hợp 1: Thuốc A giống Thuốc 1 VÀ Thuốc B giống Thuốc 2
                match_1 = min(sim_a[idx_1], sim_b[idx_2]) 
                # Trường hợp 2: Thuốc A giống Thuốc 2 VÀ Thuốc B giống Thuốc 1 (bác sĩ kê ngược thứ tự)
                match_2 = min(sim_a[idx_2], sim_b[idx_1])
                
                # Độ tự tin của cặp này là mức cao nhất giữa 2 trường hợp
                pair_confidence = max(match_1, match_2)
                
                if pair_confidence > max_confidence:
                    max_confidence = pair_confidence

            # Nếu ĐỒNG THỜI cả 2 thuốc đều giống với 1 cặp đã biết có tương tác
            if max_confidence > 0.7:  # Ngưỡng similarity cao
                return {
                    "alert_type": "ddi",
                    "severity": "moderate",
                    "message": f"⚡ Tương tác tiềm ẩn (AI dự đoán): {drug_a.name} + {drug_b.name}. "
                               f"Hai thuốc này có profile tương tự với một CẶP thuốc đã biết có tương tác. "
                               f"(Confidence: {max_confidence:.0%})",
                    "suggestion": "Cần dược sĩ xác nhận. Đây là cảnh báo từ AI prediction.",
                    "drug_names": f"{drug_a.name}, {drug_b.name}",
                }
        except Exception:
            pass

        return None

    def _build_drug_profile(self, drug: Drug) -> str:
        """Tạo text profile cho thuốc để vectorize."""
        parts = [
            drug.name or "",
            drug.generic_name or "",
            drug.category or "",
            drug.dosage_form or "",
            drug.contraindications or "",
            drug.side_effects or "",
            drug.description or "",
        ]
        return " ".join(parts)

    def _map_severity(self, severity: str) -> str:
        """Map severity từ DDI database sang hệ thống cảnh báo."""
        mapping = {
            "major": "critical",
            "moderate": "major",
            "minor": "moderate",
        }
        return mapping.get(severity.lower(), "moderate")
