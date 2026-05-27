import json
import os

def generate():
    # Load selected interactions
    data_path = os.path.join(os.path.dirname(__file__), "data", "selected_interactions.json")
    with open(data_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    drugs_list = data["drugs"]
    interactions_list = data["interactions"]
    
    # Simple categorizer
    def get_drug_info(name):
        name_lower = name.lower()
        if "statin" in name_lower:
            return {"category": "Statin", "min": 10, "max": 40, "form": "tablet"}
        if "pril" in name_lower:
            return {"category": "ACE Inhibitor", "min": 5, "max": 20, "form": "tablet"}
        if "sartan" in name_lower:
            return {"category": "ARB", "min": 25, "max": 100, "form": "tablet"}
        if "dipine" in name_lower:
            return {"category": "Calcium Channel Blocker", "min": 5, "max": 10, "form": "tablet"}
        if "olol" in name_lower:
            return {"category": "Beta Blocker", "min": 25, "max": 100, "form": "tablet"}
        if "profen" in name_lower or "fenac" in name_lower or "oxicam" in name_lower or "coxib" in name_lower:
            return {"category": "NSAID", "min": 200, "max": 800, "form": "tablet"}
        if "prazole" in name_lower:
            return {"category": "PPI", "min": 20, "max": 40, "form": "capsule"}
        if "cillin" in name_lower or "mycin" in name_lower or "floxacin" in name_lower or "cycline" in name_lower or "cepha" in name_lower:
            return {"category": "Antibiotic", "min": 250, "max": 500, "form": "tablet"}
        if "zepam" in name_lower or "zolam" in name_lower:
            return {"category": "Benzodiazepine", "min": 2, "max": 10, "form": "tablet"}
        if name_lower in ["metformin", "glimepiride", "glipizide", "glyburide", "sitagliptin", "pioglitazone", "acarbose"]:
            return {"category": "Antidiabetic", "min": 500, "max": 1000, "form": "tablet"}
        if name_lower in ["warfarin", "heparin", "rivaroxaban", "dabigatran", "clopidogrel", "acetylsalicylic acid"]:
            return {"category": "Anticoagulant/Antiplatelet", "min": 2, "max": 75, "form": "tablet"}
        if name_lower in ["tramadol", "morphine", "codeine", "fentanyl"]:
            return {"category": "Opioid", "min": 10, "max": 50, "form": "tablet"}
        return {"category": "Other", "min": 10, "max": 100, "form": "tablet"}

    lines = []
    lines.append('"""')
    lines.append('Dữ liệu mẫu cho hệ thống: thuốc, tương tác, bệnh nhân.')
    lines.append('Dữ liệu được crawl từ DDInter 2.0 và bổ sung tự động.')
    lines.append('"""')
    lines.append('from sqlalchemy.orm import Session')
    lines.append('from .models import Drug, DrugInteraction, Patient, User')
    lines.append('from passlib.context import CryptContext')
    lines.append('import json')
    lines.append('')
    lines.append('pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")')
    lines.append('')
    lines.append('def seed_database(db: Session):')
    lines.append('    """Tạo dữ liệu mẫu."""')
    lines.append('    if db.query(Drug).count() > 0:')
    lines.append('        return')
    lines.append('    print("[SEED] Dang tao du lieu mau...")')
    lines.append('')
    lines.append('    users = [')
    lines.append('        User(username="admin", password_hash=pwd_context.hash("admin123"),')
    lines.append('             full_name="Admin Hệ thống", role="admin", email="admin@hospital.vn"),')
    lines.append('        User(username="bacsi01", password_hash=pwd_context.hash("doctor123"),')
    lines.append('             full_name="BS. Nguyễn Văn An", role="doctor", email="an.nguyen@hospital.vn"),')
    lines.append('        User(username="duocsi01", password_hash=pwd_context.hash("pharma123"),')
    lines.append('             full_name="DS. Trần Thị Bình", role="pharmacist", email="binh.tran@hospital.vn"),')
    lines.append('    ]')
    lines.append('    db.add_all(users)')
    lines.append('    db.flush()')
    lines.append('')
    lines.append('    drugs_data = [')
    
    for d in drugs_list:
        info = get_drug_info(d)
        desc = f"Thuốc {d} thuộc nhóm {info['category']}"
        lines.append(f'        Drug(name="{d}", generic_name="{d}", category="{info["category"]}", dosage_form="{info["form"]}", standard_dose_min={info["min"]}, standard_dose_max={info["max"]}, unit="mg", frequency="1-2 lần/ngày", contraindications=json.dumps([]), description="{desc}"),')
    
    lines.append('    ]')
    lines.append('    db.add_all(drugs_data)')
    lines.append('    db.flush()')
    lines.append('')
    lines.append('    drug_map = {d.name: d.id for d in drugs_data}')
    lines.append('    interactions = [')
    
    for inter in interactions_list:
        level_map = {"Major": "major", "Moderate": "moderate", "Minor": "minor"}
        severity = level_map.get(inter["level"], "moderate")
        desc = f"Tương tác {inter['level']} giữa {inter['drug_a']} và {inter['drug_b']}."
        lines.append(f'        DrugInteraction(drug_a_id=drug_map["{inter["drug_a"]}"], drug_b_id=drug_map["{inter["drug_b"]}"], severity="{severity}", description="{desc}", mechanism="Tham khảo cơ sở dữ liệu DDInter", management="Cân nhắc điều chỉnh liều hoặc đổi thuốc thay thế."),')
    
    lines.append('    ]')
    lines.append('    db.add_all(interactions)')
    lines.append('    db.flush()')
    lines.append('')
    lines.append('    patients = [')
    lines.append('        Patient(name="Nguyễn Văn Minh", date_of_birth="1955-03-15", gender="Nam", weight=65, height=168, allergies=json.dumps(["Penicillin", "Aspirin"]), medical_conditions=json.dumps(["tăng huyết áp", "đái tháo đường type 2", "loét dạ dày"]), kidney_function="moderate", liver_function="normal"),')
    lines.append('        Patient(name="Trần Thị Hoa", date_of_birth="1970-08-22", gender="Nữ", weight=55, height=158, allergies=json.dumps([]), medical_conditions=json.dumps(["hen suyễn", "viêm khớp"]), kidney_function="normal", liver_function="normal"),')
    lines.append('        Patient(name="Lê Hoàng Nam", date_of_birth="1948-12-01", gender="Nam", weight=72, height=170, allergies=json.dumps(["NSAID"]), medical_conditions=json.dumps(["suy tim", "rung nhĩ", "suy thận mạn"]), kidney_function="severe", liver_function="mild"),')
    lines.append('        Patient(name="Phạm Thị Lan", date_of_birth="1985-05-10", gender="Nữ", weight=48, height=155, allergies=json.dumps([]), medical_conditions=json.dumps(["trầm cảm", "mất ngủ"]), kidney_function="normal", liver_function="normal"),')
    lines.append('        Patient(name="Võ Đức Thắng", date_of_birth="1962-11-30", gender="Nam", weight=85, height=175, allergies=json.dumps(["Sulfonamide"]), medical_conditions=json.dumps(["đái tháo đường type 2", "tăng cholesterol", "tăng huyết áp"]), kidney_function="mild", liver_function="normal"),')
    lines.append('        Patient(name="Lê Thị Mai", date_of_birth="1990-02-14", gender="Nữ", weight=50, height=160, allergies=json.dumps(["Ibuprofen"]), medical_conditions=json.dumps(["viêm dạ dày"]), kidney_function="normal", liver_function="normal"),')
    lines.append('        Patient(name="Hoàng Văn Dũng", date_of_birth="1980-07-20", gender="Nam", weight=75, height=172, allergies=json.dumps([]), medical_conditions=json.dumps(["gout", "tăng huyết áp"]), kidney_function="mild", liver_function="normal"),')
    lines.append('        Patient(name="Đặng Thị Cúc", date_of_birth="1945-10-05", gender="Nữ", weight=45, height=150, allergies=json.dumps([]), medical_conditions=json.dumps(["loãng xương", "đái tháo đường type 2"]), kidney_function="moderate", liver_function="moderate"),')
    lines.append('        Patient(name="Ngô Văn Tài", date_of_birth="1975-09-12", gender="Nam", weight=80, height=165, allergies=json.dumps(["Cephalexin"]), medical_conditions=json.dumps(["tăng mỡ máu"]), kidney_function="normal", liver_function="mild"),')
    lines.append('        Patient(name="Trịnh Thị Tâm", date_of_birth="2000-01-01", gender="Nữ", weight=52, height=162, allergies=json.dumps([]), medical_conditions=json.dumps([]), kidney_function="normal", liver_function="normal"),')
    lines.append('    ]')
    lines.append('    db.add_all(patients)')
    lines.append('    db.commit()')
    lines.append('    print(f"[OK] Da tao: {len(users)} users, {len(drugs_data)} thuoc, {len(interactions)} tuong tac, {len(patients)} benh nhan")')
    
    out_path = os.path.join(os.path.dirname(__file__), "app", "seed_data.py")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("Generated app/seed_data.py")

if __name__ == "__main__":
    generate()
