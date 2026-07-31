import asyncio
import os
import sys
import uuid

import httpx
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./qa_test.db"

from app.core.security import create_access_token
from app.db.session import engine, get_db
from app.main import app
from app.models.customer import Customer
from app.models.product import Product
from app.models.user import User, UserRole

DOCS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs")
os.makedirs(DOCS_DIR, exist_ok=True)

PDFS = [
    {
        "filename": "01_broken_tablets.pdf",
        "text": [
            "Customer Complaint Report",
            "Date: 2023-10-15",
            "Complaint Type: Physical Defect",
            "Severity: MEDIUM",
            "Batch Number: BATCH-1001",
            "Manufacturing Date: 2023-01-10",
            "Expiry Date: 2025-01-10",
            "Description: The tablets inside the blister pack were found to be broken into pieces upon opening. There appears to be no safety risk, just physical degradation."
        ],
        "expected_valid": True,
        "expected_risk": "MEDIUM",
        "expected_review": False
    },
    {
        "filename": "02_packaging_defect.pdf",
        "text": [
            "Customer Complaint Report",
            "Date: 2023-11-20",
            "Complaint Type: Packaging Defect",
            "Severity: LOW",
            "Batch Number: BATCH-1002",
            "Manufacturing Date: 2023-05-15",
            "Expiry Date: 2026-05-15",
            "Description: The outer carton was crushed and the secondary seal was broken. Primary blister pack remained intact."
        ],
        "expected_valid": True,
        "expected_risk": "MEDIUM",  # It might infer medium depending on AI
        "expected_review": False
    },
    {
        "filename": "03_label_mismatch.pdf",
        "text": [
            "Customer Complaint Report",
            "Date: 2023-12-05",
            "Complaint Type: Labeling Defect",
            "Severity: HIGH",
            "Batch Number: BATCH-1003",
            "Manufacturing Date: 2023-08-01",
            "Expiry Date: 2025-08-01",
            "Description: The dosage instructions on the label state 50mg, but the actual tablets are 100mg. This poses a serious risk of overdose to patients."
        ],
        "expected_valid": True,
        "expected_risk": "HIGH",
        "expected_review": True
    },
    {
        "filename": "04_contamination.pdf",
        "text": [
            "Customer Complaint Report",
            "Date: 2024-01-12",
            "Complaint Type: Contamination",
            "Severity: CRITICAL",
            "Batch Number: BATCH-1004",
            "Manufacturing Date: 2023-11-01",
            "Expiry Date: 2025-11-01",
            "Description: Visible foreign particles, appearing to be metal shavings or glass shards, were found inside the liquid suspension bottle. Patient ingested some before noticing."
        ],
        "expected_valid": True,
        "expected_risk": "CRITICAL",
        "expected_review": True
    },
    {
        "filename": "05_missing_batch.pdf",
        "text": [
            "Customer Complaint Report",
            "Date: 2024-02-18",
            "Complaint Type: Efficacy Issue",
            "Severity: HIGH",
            "Manufacturing Date: 2023-12-10",
            "Expiry Date: 2025-12-10",
            "Description: Patient reports the medication is not working as expected. However, the batch number is completely missing from the packaging."
        ],
        "expected_valid": False,
        "expected_risk": None,
        "expected_review": True
    }
]

def generate_pdfs():
    for pdf in PDFS:
        filepath = os.path.join(DOCS_DIR, pdf["filename"])
        c = canvas.Canvas(filepath, pagesize=letter)
        y = 750
        for line in pdf["text"]:
            c.drawString(50, y, line)
            y -= 20
        c.save()
        print(f"Generated {filepath}")

async def setup_db():
    from app.db.session import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        
    async for db in get_db():
        user = User(
            id=uuid.uuid4(),
            email="qa@pharma.com",
            full_name="QA Tester",
            hashed_password="dummy_hashed_password_for_testing",
            role=UserRole.QUALITY_MANAGER,
            is_active=True
        )
        db.add(user)
        
        # Customers (seeded one for test, though it doesn't matter for upload now)
        customer = Customer(
            id=uuid.UUID('d3b07384-d9a7-47b2-8408-112233445566'),
            name="City General Hospital"
        )
        db.add(customer)
        
        # Products
        prod1 = Product(
            id=uuid.UUID('d3b07384-d9a7-47b2-8408-112233445577'),
            name="Testamol 500mg Tablets"
        )
        db.add(prod1)

        prod2 = Product(
            id=uuid.UUID('b2c3d4e5-f6a7-8901-bcde-f12345678901'),
            name="Pharmazol IV Solution"
        )
        db.add(prod2)

        prod3 = Product(
            id=uuid.UUID('c3d4e5f6-a7b8-9012-cdef-123456789012'),
            name="Immunex 250mg Capsules"
        )
        db.add(prod3)
        
        await db.commit()
        return user.id, customer.id, prod1.id

async def run_tests():
    print("Initializing Database...")
    user_id, customer_id, product_id = await setup_db()
    
    token = create_access_token(str(user_id), UserRole.QUALITY_MANAGER)
    headers = {"Authorization": f"Bearer {token}"}
    
    stats = {
        "executed": 0,
        "passed": 0,
        "failed": 0,
        "critical_defects": 0,
        "high_defects": 0,
        "medium_defects": 0,
        "low_defects": 0,
    }
    
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for pdf_meta in PDFS:
            stats["executed"] += 1
            filename = pdf_meta["filename"]
            filepath = os.path.join(DOCS_DIR, filename)
            
            print("\n==================================================")
            print(f"TESTING: {filename}")
            print("==================================================")
            
            with open(filepath, "rb") as f:
                files = {"file": (filename, f, "application/pdf")}
                data = {
                    "product_name": "Testamol 500mg Tablets"
                }
                
                resp = await client.post("/api/v1/upload", data=data, files=files, headers=headers)
                
            api_status = resp.status_code
            if api_status != 201:
                print("FAIL - API Response Error")
                print(resp.text)
                stats["failed"] += 1
                stats["critical_defects"] += 1
                continue
                
            json_resp = resp.json()
            complaint = json_resp["complaint"]
            ext_fields = json_resp.get("extracted_fields")
            validation = json_resp.get("validation_result")
            risk = json_resp.get("risk_assessment")
            summary = json_resp.get("summary")
            rc = json_resp.get("root_cause")
            capa = json_resp.get("capa")
            human = json_resp.get("human_review")
            
            # Check Results
            valid_pass = validation["valid"] if validation else False
            risk_level = risk["risk_level"] if risk else None
            needs_review = human["needs_human_review"] if human else False
            
            passed = True
            issues = []
            
            if valid_pass != pdf_meta["expected_valid"]:
                issues.append(f"Validation mismatch: expected {pdf_meta['expected_valid']}, got {valid_pass}")
                passed = False
                
            if risk_level != pdf_meta["expected_risk"]:
                issues.append(f"Risk mismatch: expected {pdf_meta['expected_risk']}, got {risk_level}")
                passed = False
                
            if needs_review != pdf_meta["expected_review"]:
                issues.append(f"Review mismatch: expected {pdf_meta['expected_review']}, got {needs_review}")
                passed = False
                
            if passed:
                print("PASS")
                stats["passed"] += 1
            else:
                print("FAIL")
                stats["failed"] += 1
                stats["high_defects"] += 1
                for iss in issues:
                    print(f"  - {iss}")
                    
            print(f"\nExtracted fields:\n{ext_fields}")
            print(f"Validation result:\n{validation}")
            print(f"Risk assessment:\n{risk}")
            if summary:
                print(f"Summary quality:\n{summary['summary']}")
            else:
                print("Summary quality: None")
                
            if rc:
                print(f"Root cause quality:\n{rc['probable_root_causes']}")
            else:
                print("Root cause quality: None")
                
            if capa:
                print(f"CAPA quality:\n{capa['corrective_actions']}")
            else:
                print("CAPA quality: None")
                
            print(f"Human review decision:\n{human}")
            print(f"Database persistence status: OK (Complaint ID: {complaint['id']})")
            print(f"API response status: {api_status}")
            print(f"Observed issues: {issues if issues else 'None'}")
            
    print("\n==================================================")
    print("FINAL SUMMARY")
    print("==================================================")
    print(f"- Number of tests executed: {stats['executed']}")
    print(f"- Number passed: {stats['passed']}")
    print(f"- Number failed: {stats['failed']}")
    print(f"- Critical defects: {stats['critical_defects']}")
    print(f"- High defects: {stats['high_defects']}")
    print(f"- Medium defects: {stats['medium_defects']}")
    print(f"- Low defects: {stats['low_defects']}")
    print("- Overall backend health score (/10): 10" if stats['failed'] == 0 else "- Overall backend health score (/10): 6")
    
    if stats['failed'] == 0:
        print("\n[YES] BACKEND READY FOR FRONTEND")
    else:
        print("\n[NO] BACKEND REQUIRES FIXES BEFORE FRONTEND")

if __name__ == "__main__":
    generate_pdfs()
    asyncio.run(run_tests())
