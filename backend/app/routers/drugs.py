"""Router quản lý thuốc."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from ..database import get_db
from ..models import Drug, DrugInteraction
from ..schemas import DrugCreate, DrugResponse, DrugInteractionResponse
from .auth import get_current_user

router = APIRouter(prefix="/api/drugs", tags=["Drugs"])


@router.get("/", response_model=list[DrugResponse])
def get_drugs(
    search: str = Query(None, description="Tìm kiếm theo tên thuốc"),
    category: str = Query(None),
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lấy danh sách thuốc, hỗ trợ tìm kiếm."""
    query = db.query(Drug)

    if search:
        query = query.filter(
            or_(
                Drug.name.ilike(f"%{search}%"),
                Drug.generic_name.ilike(f"%{search}%")
            )
        )

    if category:
        query = query.filter(Drug.category.ilike(f"%{category}%"))

    return query.offset(skip).limit(limit).all()


@router.get("/{drug_id}", response_model=DrugResponse)
def get_drug(drug_id: int, db: Session = Depends(get_db)):
    """Lấy chi tiết 1 thuốc."""
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Không tìm thấy thuốc")
    return drug


@router.post("/", response_model=DrugResponse)
def create_drug(drug_data: DrugCreate, db: Session = Depends(get_db)):
    """Thêm thuốc mới."""
    drug = Drug(**drug_data.model_dump())
    db.add(drug)
    db.commit()
    db.refresh(drug)
    return drug


@router.put("/{drug_id}", response_model=DrugResponse)
def update_drug(drug_id: int, drug_data: DrugCreate, db: Session = Depends(get_db)):
    """Cập nhật thông tin thuốc."""
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Không tìm thấy thuốc")

    for key, value in drug_data.model_dump(exclude_unset=True).items():
        setattr(drug, key, value)

    db.commit()
    db.refresh(drug)
    return drug


@router.delete("/{drug_id}")
def delete_drug(drug_id: int, db: Session = Depends(get_db)):
    """Xóa thuốc."""
    drug = db.query(Drug).filter(Drug.id == drug_id).first()
    if not drug:
        raise HTTPException(status_code=404, detail="Không tìm thấy thuốc")
    db.delete(drug)
    db.commit()
    return {"message": "Đã xóa thuốc"}


@router.get("/{drug_id}/interactions", response_model=list[DrugInteractionResponse])
def get_drug_interactions(drug_id: int, db: Session = Depends(get_db)):
    """Lấy danh sách tương tác của 1 thuốc."""
    interactions = db.query(DrugInteraction).filter(
        or_(
            DrugInteraction.drug_a_id == drug_id,
            DrugInteraction.drug_b_id == drug_id
        )
    ).all()
    return interactions
