"""
Crawl du lieu tu DDInter 2.0 (https://ddinter2.scbdd.com)
Nguon: Open-access database for drug-drug interactions
Ref: DDInter 2.0 - Nucleic Acids Research, 2024

Script nay:
1. Download CSV tu DDInter 2.0 theo ATC code
2. Filter thuoc pho bien tai Viet Nam
3. Export ra JSON chuan hoa
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import csv
import json
import os
import time
import httpx
from io import StringIO
from collections import Counter

# Thuốc phổ biến tại Việt Nam (100 thuốc được chọn lọc)
# Danh sách này dựa trên: Dược thư Quốc gia VN, MIMS VN, và thực tế lâm sàng
VN_COMMON_DRUGS = {
    # === TIM MẠCH (Cardiovascular) ===
    "Warfarin", "Acetylsalicylic acid", "Atorvastatin", "Simvastatin", "Rosuvastatin",
    "Metoprolol", "Atenolol", "Bisoprolol", "Propranolol", "Carvedilol",
    "Amlodipine", "Nifedipine", "Felodipine", "Diltiazem", "Verapamil",
    "Enalapril", "Lisinopril", "Ramipril", "Captopril", "Perindopril",
    "Losartan", "Valsartan", "Irbesartan", "Telmisartan",
    "Hydrochlorothiazide", "Furosemide", "Spironolactone", "Indapamide",
    "Clopidogrel", "Digoxin", "Amiodarone", "Heparin",
    "Rivaroxaban", "Dabigatran",
    
    # === GIẢM ĐAU / KHÁNG VIÊM (Analgesic/Anti-inflammatory) ===
    "Ibuprofen", "Diclofenac", "Naproxen", "Meloxicam", "Celecoxib",
    "Indomethacin", "Piroxicam",
    "Tramadol", "Morphine", "Codeine", "Fentanyl",
    
    # === TIÊU HÓA (GI) ===
    "Omeprazole", "Esomeprazole", "Lansoprazole", "Pantoprazole", "Rabeprazole",
    "Metoclopramide", "Domperidone",
    
    # === TIỂU ĐƯỜNG (Diabetes) ===
    "Metformin", "Glimepiride", "Glipizide", "Glyburide",
    "Sitagliptin", "Pioglitazone", "Acarbose",
    
    # === KHÁNG SINH (Antibiotics) ===
    "Amoxicillin", "Ciprofloxacin", "Levofloxacin", "Azithromycin",
    "Clarithromycin", "Doxycycline", "Metronidazole",
    "Cephalexin", "Ceftriaxone", "Gentamicin", "Vancomycin",
    "Trimethoprim", "Clindamycin", "Rifampicin",
    
    # === THẦN KINH / TÂM THẦN (Neuro/Psych) ===
    "Diazepam", "Lorazepam", "Alprazolam", "Midazolam", "Clonazepam",
    "Sertraline", "Fluoxetine", "Paroxetine", "Amitriptyline", "Escitalopram",
    "Phenytoin", "Carbamazepine", "Valproic acid", "Levetiracetam",
    "Haloperidol", "Risperidone", "Quetiapine",
    
    # === CORTICOSTEROID ===
    "Prednisolone", "Dexamethasone", "Methylprednisolone", "Hydrocortisone",
    
    # === KHÁC ===
    "Allopurinol", "Colchicine",  # Gout
    "Methotrexate", "Cyclosporine",  # Immunosuppressant
    "Theophylline", "Salbutamol",  # Respiratory
    "Levothyroxine",  # Thyroid
    "Lithium",  # Mood stabilizer
}

# Mapping tên DDInter → tên phổ biến (một số thuốc có tên khác trong DDInter)
NAME_MAPPING = {
    "Acetylsalicylic acid": "Aspirin",
    "Glyburide": "Glibenclamide",
    "Salbutamol": "Albuterol",
}

# DDInter2 ATC codes to download
ATC_CODES = ["A", "B", "C", "J", "M", "N", "R"]
BASE_URL = "https://ddinter2.scbdd.com/static/media/download/ddinter_downloads_code_{}.csv"

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RAW_DIR = os.path.join(DATA_DIR, "ddinter_raw")


def download_csv(atc_code: str) -> str:
    """Download CSV file for an ATC code."""
    url = BASE_URL.format(atc_code)
    cache_file = os.path.join(RAW_DIR, f"ddinter_{atc_code}.csv")
    
    if os.path.exists(cache_file):
        print(f"  [CACHE] Using cached {cache_file}")
        with open(cache_file, "r", encoding="utf-8") as f:
            return f.read()
    
    print(f"  [DOWNLOAD] {url}")
    try:
        resp = httpx.get(url, timeout=60, follow_redirects=True)
        resp.raise_for_status()
        content = resp.text
        
        # Cache to file
        os.makedirs(RAW_DIR, exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as f:
            f.write(content)
        
        return content
    except Exception as e:
        print(f"  [ERROR] Failed to download {atc_code}: {e}")
        return ""


def parse_interactions(csv_text: str) -> list[dict]:
    """Parse DDInter CSV into list of interactions."""
    interactions = []
    reader = csv.DictReader(StringIO(csv_text))
    
    for row in reader:
        try:
            interactions.append({
                "id_a": row.get("DDInterID_A", "").strip(),
                "drug_a": row.get("Drug_A", "").strip(),
                "id_b": row.get("DDInterID_B", "").strip(),
                "drug_b": row.get("Drug_B", "").strip(),
                "level": row.get("Level", "").strip(),
            })
        except Exception:
            continue
    
    return interactions


def filter_vn_interactions(all_interactions: list[dict]) -> tuple[set, list[dict]]:
    """Filter interactions to only include VN common drugs."""
    vn_names_lower = {d.lower() for d in VN_COMMON_DRUGS}
    
    filtered = []
    found_drugs = set()
    seen = set()
    
    for inter in all_interactions:
        a = inter["drug_a"]
        b = inter["drug_b"]
        a_lower = a.lower()
        b_lower = b.lower()
        
        if a_lower in vn_names_lower and b_lower in vn_names_lower:
            # Deduplicate (A,B) and (B,A)
            key = tuple(sorted([a_lower, b_lower])) + (inter["level"],)
            if key not in seen:
                seen.add(key)
                filtered.append(inter)
                found_drugs.add(a)
                found_drugs.add(b)
    
    return found_drugs, filtered


def main():
    print("=" * 60)
    print("DDInter 2.0 Crawler - Lam giau du lieu thuoc")
    print("=" * 60)
    
    os.makedirs(RAW_DIR, exist_ok=True)
    
    # 1. Download all CSVs
    all_interactions = []
    for code in ATC_CODES:
        print(f"\n[ATC {code}] Downloading...")
        csv_text = download_csv(code)
        if csv_text:
            interactions = parse_interactions(csv_text)
            print(f"  Parsed {len(interactions)} interactions")
            all_interactions.extend(interactions)
        time.sleep(1)  # Polite delay
    
    print(f"\n[TOTAL] {len(all_interactions)} raw interactions from DDInter2")
    
    # 2. Deduplicate
    seen = set()
    unique = []
    for inter in all_interactions:
        key = tuple(sorted([inter["drug_a"].lower(), inter["drug_b"].lower()]))
        if key not in seen:
            seen.add(key)
            unique.append(inter)
    
    print(f"[UNIQUE] {len(unique)} unique interactions")
    
    # 3. Filter VN common drugs
    found_drugs, vn_interactions = filter_vn_interactions(unique)
    
    print(f"\n[VN FILTER] Found {len(found_drugs)} VN common drugs with {len(vn_interactions)} interactions")
    
    # 4. Statistics
    severity_counts = Counter(i["level"] for i in vn_interactions)
    print(f"  Major: {severity_counts.get('Major', 0)}")
    print(f"  Moderate: {severity_counts.get('Moderate', 0)}")
    print(f"  Minor: {severity_counts.get('Minor', 0)}")
    
    print(f"\nDrugs found: {sorted(found_drugs)}")
    
    # 5. Export
    output = {
        "source": "DDInter 2.0 (https://ddinter2.scbdd.com)",
        "license": "Open-access for research and academic use",
        "citation": "Xiong G, et al. DDInter 2.0: an updated database for drug-drug interactions. Nucleic Acids Res. 2024.",
        "total_drugs": len(found_drugs),
        "total_interactions": len(vn_interactions),
        "drugs": sorted(list(found_drugs)),
        "interactions": vn_interactions,
    }
    
    output_file = os.path.join(DATA_DIR, "ddinter_vn_filtered.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\n[SAVED] {output_file}")
    print("=" * 60)
    print("DONE! Crawl va filter hoan tat.")
    print(f"Ket qua: {len(found_drugs)} thuoc, {len(vn_interactions)} tuong tac")
    print("=" * 60)


if __name__ == "__main__":
    main()
