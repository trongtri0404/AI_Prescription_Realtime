"""
Script tao seed_data_enriched.py tu du lieu DDInter2 da crawl.
Loc 500 tuong tac quan trong nhat va tao file seed_data moi.
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import json
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def load_crawled_data():
    with open(os.path.join(DATA_DIR, "ddinter_vn_filtered.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def select_top_interactions(data, max_count=500):
    """Select top interactions: all Major + top Moderate by frequency."""
    interactions = data["interactions"]
    
    # All Major interactions
    major = [i for i in interactions if i["level"] == "Major"]
    moderate = [i for i in interactions if i["level"] == "Moderate"]
    minor = [i for i in interactions if i["level"] == "Minor"]
    
    print(f"Total: {len(interactions)}")
    print(f"  Major: {len(major)}")
    print(f"  Moderate: {len(moderate)}")
    print(f"  Minor: {len(minor)}")
    
    selected = major.copy()  # All major
    
    # Add moderate until we hit max_count
    remaining = max_count - len(selected)
    if remaining > 0:
        selected.extend(moderate[:remaining])
    
    # Find all drugs involved in selected interactions
    drugs_in_selected = set()
    for inter in selected:
        drugs_in_selected.add(inter["drug_a"])
        drugs_in_selected.add(inter["drug_b"])
    
    print(f"\nSelected: {len(selected)} interactions involving {len(drugs_in_selected)} drugs")
    return selected, sorted(drugs_in_selected)


def main():
    data = load_crawled_data()
    selected_interactions, drugs_list = select_top_interactions(data, max_count=500)
    
    print(f"\nDrugs ({len(drugs_list)}):")
    for d in drugs_list:
        print(f"  - {d}")
    
    print(f"\nInteraction severity breakdown:")
    from collections import Counter
    c = Counter(i["level"] for i in selected_interactions)
    for k, v in c.most_common():
        print(f"  {k}: {v}")
    
    # Save filtered interactions
    output = {
        "drugs": drugs_list,
        "interactions": selected_interactions,
    }
    
    out_file = os.path.join(DATA_DIR, "selected_interactions.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    
    print(f"\nSaved to {out_file}")


if __name__ == "__main__":
    main()
