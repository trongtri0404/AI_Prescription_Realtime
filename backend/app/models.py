from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, Table
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class User(Base):
    """Bảng người dùng: Bác sĩ, Dược sĩ, Admin."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False, default="doctor")  # doctor, pharmacist, admin
    email = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

    prescriptions = relationship("Prescription", back_populates="doctor")


class Patient(Base):
    """Bảng bệnh nhân."""
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    date_of_birth = Column(String(10))
    gender = Column(String(10))
    weight = Column(Float)
    height = Column(Float)
    allergies = Column(Text, default="")           # JSON string list
    medical_conditions = Column(Text, default="")  # JSON string list
    kidney_function = Column(String(20), default="normal")  # normal, mild, moderate, severe
    liver_function = Column(String(20), default="normal")
    created_at = Column(DateTime, default=datetime.utcnow)

    prescriptions = relationship("Prescription", back_populates="patient")


class Drug(Base):
    """Bảng thuốc."""
    __tablename__ = "drugs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    generic_name = Column(String(100), index=True)
    category = Column(String(100))
    dosage_form = Column(String(50))      # tablet, capsule, injection, syrup
    standard_dose_min = Column(Float)      # mg
    standard_dose_max = Column(Float)      # mg
    unit = Column(String(20), default="mg")
    frequency = Column(String(50))         # e.g., "1-3 times/day"
    contraindications = Column(Text, default="")  # JSON string list
    side_effects = Column(Text, default="")
    description = Column(Text, default="")

    interactions_as_a = relationship("DrugInteraction", foreign_keys="DrugInteraction.drug_a_id", back_populates="drug_a")
    interactions_as_b = relationship("DrugInteraction", foreign_keys="DrugInteraction.drug_b_id", back_populates="drug_b")


class DrugInteraction(Base):
    """Bảng tương tác thuốc (Drug-Drug Interaction)."""
    __tablename__ = "drug_interactions"

    id = Column(Integer, primary_key=True, index=True)
    drug_a_id = Column(Integer, ForeignKey("drugs.id"), nullable=False)
    drug_b_id = Column(Integer, ForeignKey("drugs.id"), nullable=False)
    severity = Column(String(20), nullable=False)  # major, moderate, minor
    description = Column(Text)
    mechanism = Column(Text)
    management = Column(Text)

    drug_a = relationship("Drug", foreign_keys=[drug_a_id], back_populates="interactions_as_a")
    drug_b = relationship("Drug", foreign_keys=[drug_b_id], back_populates="interactions_as_b")


class Prescription(Base):
    """Bảng đơn thuốc."""
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    diagnosis = Column(Text)
    notes = Column(Text)
    status = Column(String(20), default="draft")  # draft, confirmed, cancelled
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    patient = relationship("Patient", back_populates="prescriptions")
    doctor = relationship("User", back_populates="prescriptions")
    items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="prescription", cascade="all, delete-orphan")


class PrescriptionItem(Base):
    """Bảng chi tiết đơn thuốc (từng thuốc trong đơn)."""
    __tablename__ = "prescription_items"

    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    drug_id = Column(Integer, ForeignKey("drugs.id"), nullable=False)
    dosage = Column(Float, nullable=False)         # liều dùng (mg)
    frequency = Column(String(50), nullable=False)  # e.g., "2 times/day"
    duration_days = Column(Integer, default=7)
    instructions = Column(Text, default="")

    prescription = relationship("Prescription", back_populates="items")
    drug = relationship("Drug")


class Alert(Base):
    """Bảng cảnh báo AI."""
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    alert_type = Column(String(30), nullable=False)  # ddi, dosage, contraindication, duplicate
    severity = Column(String(20), nullable=False)      # critical, major, moderate, minor
    message = Column(Text, nullable=False)
    suggestion = Column(Text)
    drug_names = Column(Text)          # thuốc liên quan
    is_overridden = Column(Boolean, default=False)
    override_reason = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    prescription = relationship("Prescription", back_populates="alerts")
