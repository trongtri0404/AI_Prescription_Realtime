# 🏥 AI Prescription Error Detection System
# Hệ thống AI phát hiện sai sót trong kê đơn thuốc

## Giới thiệu

Ứng dụng web AI real-time hỗ trợ bác sĩ và dược sĩ phát hiện sai sót trong kê đơn thuốc, bao gồm:

- **Tương tác thuốc (DDI)**: Phát hiện Drug-Drug Interaction nguy hiểm
- **Liều lượng bất thường**: Kiểm tra liều cao/thấp bất thường theo bệnh nhân
- **Chống chỉ định**: Kiểm tra thuốc vs bệnh lý/dị ứng
- **Trùng lặp thuốc**: Phát hiện kê ≥2 thuốc cùng nhóm

## Nguồn dữ liệu
- **DDInter 2.0**: Cơ sở dữ liệu mã nguồn mở về tương tác thuốc-thuốc. Dữ liệu được crawl và lọc cho các thuốc phổ biến tại Việt Nam. Trích dẫn: *Xiong G, et al. DDInter 2.0: an updated database for drug-drug interactions. Nucleic Acids Res. 2024.*

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | FastAPI (Python 3.11) |
| Frontend | React 18 + Vite |
| Database | SQLite |
| AI/ML | scikit-learn, TF-IDF |
| Container | Docker + Docker Compose |

## Cài đặt & Chạy

### Cách 1: Chạy trực tiếp

```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (terminal khác)
cd frontend
npm install
npm run dev
```

### Cách 2: Docker Compose

```bash
docker compose up --build
```

### Truy cập

- Frontend: http://localhost:3000
- Backend API Docs: http://localhost:8000/docs
- Backend ReDoc: http://localhost:8000/redoc

### Tài khoản demo

| Vai trò | Username | Password |
|---------|----------|----------|
| Bác sĩ | bacsi01 | doctor123 |
| Dược sĩ | duocsi01 | pharma123 |
| Admin | admin | admin123 |

## Cấu trúc project

```
AI_real-time/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app
│   │   ├── database.py          # Database setup
│   │   ├── models.py            # SQLAlchemy models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── seed_data.py         # Sample data
│   │   ├── routers/
│   │   │   ├── auth.py          # Authentication
│   │   │   ├── drugs.py         # Drug CRUD
│   │   │   ├── patients.py      # Patient CRUD
│   │   │   └── prescriptions.py # Prescriptions + AI
│   │   └── ai_engine/
│   │       ├── engine.py        # AI orchestrator
│   │       ├── ddi_checker.py   # DDI checking
│   │       ├── dosage_checker.py # Dosage checking
│   │       └── contraindication_checker.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── index.css
│   │   ├── pages/
│   │   │   ├── LoginPage.jsx
│   │   │   ├── DashboardPage.jsx
│   │   │   ├── PrescriptionPage.jsx
│   │   │   ├── DrugsPage.jsx
│   │   │   └── AlertsPage.jsx
│   │   └── services/
│   │       └── api.js
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## Tác giả

Sinh viên IUH - Môn Công nghệ mới
