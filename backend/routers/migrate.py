from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
from fastapi.responses import StreamingResponse

router = APIRouter()

# Input schema
class MigrateCredentials(BaseModel):
    tenant_id: str
    subscription_id: str
    client_id: str
    client_secret: str
    resource_group: str   # RG where appliance/migrate project exists
    migrate_project: str  # Azure Migrate project name


# Get Azure token
def get_access_token(tenant_id, client_id, client_secret):
    url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/token"
    data = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "resource": "https://management.azure.com/"
    }
    resp = requests.post(url, data=data)
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail=f"Azure auth failed: {resp.text}")
    return resp.json()["access_token"]


# -------------------------------
# DISCOVERY REPORT
# -------------------------------
@router.post("/azure-migrate/discovery-report")
def get_discovery_report(creds: MigrateCredentials):
    token = get_access_token(creds.tenant_id, creds.client_id, creds.client_secret)
    headers = {"Authorization": f"Bearer {token}"}

    # Azure REST API - Get discovered machines in a migrate project
    url = f"https://management.azure.com/subscriptions/{creds.subscription_id}/resourceGroups/{creds.resource_group}/providers/Microsoft.Migrate/migrateProjects/{creds.migrate_project}/machines?api-version=2018-09-01-preview"
    resp = requests.get(url, headers=headers)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Failed to fetch discovery data: {resp.text}")

    discovery_data = resp.json()

    # Generate PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.drawString(100, 750, f"Azure Migrate Discovery Report - {creds.migrate_project}")
    y = 730
    for machine in discovery_data.get("value", []):
        c.drawString(100, y, f"- {machine['name']} | Type: {machine['type']}")
        y -= 20
        if y < 100:  # new page if overflow
            c.showPage()
            y = 750
    c.save()
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=discovery_report_{creds.migrate_project}.pdf"
    })


# -------------------------------
# ASSESSMENT REPORT
# -------------------------------
@router.post("/azure-migrate/assessment-report")
def get_assessment_report(creds: MigrateCredentials):
    token = get_access_token(creds.tenant_id, creds.client_id, creds.client_secret)
    headers = {"Authorization": f"Bearer {token}"}

    # Azure REST API - Get assessments inside a migrate project
    url = f"https://management.azure.com/subscriptions/{creds.subscription_id}/resourceGroups/{creds.resource_group}/providers/Microsoft.Migrate/migrateProjects/{creds.migrate_project}/assessments?api-version=2018-09-01-preview"
    resp = requests.get(url, headers=headers)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Failed to fetch assessment data: {resp.text}")

    assessment_data = resp.json()

    # Generate PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.drawString(100, 750, f"Azure Migrate Assessment Report - {creds.migrate_project}")
    y = 730
    for assess in assessment_data.get("value", []):
        props = assess.get("properties", {})
        c.drawString(100, y, f"- {assess['name']} | Status: {props.get('status', 'N/A')}")
        y -= 20
        if "summary" in props:
            c.drawString(120, y, f"  Summary: {props['summary']}")
            y -= 20
        if y < 100:
            c.showPage()
            y = 750
    c.save()
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=assessment_report_{creds.migrate_project}.pdf"
    })


# -------------------------------
# COMBINED REPORT (Discovery + Assessment)
# -------------------------------
@router.post("/azure-migrate/combined-report")
def get_combined_report(creds: MigrateCredentials):
    token = get_access_token(creds.tenant_id, creds.client_id, creds.client_secret)
    headers = {"Authorization": f"Bearer {token}"}

    # Discovery data
    disc_url = f"https://management.azure.com/subscriptions/{creds.subscription_id}/resourceGroups/{creds.resource_group}/providers/Microsoft.Migrate/migrateProjects/{creds.migrate_project}/machines?api-version=2018-09-01-preview"
    disc_resp = requests.get(disc_url, headers=headers).json()

    # Assessment data
    assess_url = f"https://management.azure.com/subscriptions/{creds.subscription_id}/resourceGroups/{creds.resource_group}/providers/Microsoft.Migrate/migrateProjects/{creds.migrate_project}/assessments?api-version=2018-09-01-preview"
    assess_resp = requests.get(assess_url, headers=headers).json()

    # PDF
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(100, 760, f"Azure Migrate Combined Report - {creds.migrate_project}")
    c.setFont("Helvetica", 12)

    # Discovery section
    y = 730
    c.drawString(100, y, "=== Discovery Data ===")
    y -= 20
    for machine in disc_resp.get("value", []):
        c.drawString(100, y, f"- {machine['name']} | Type: {machine['type']}")
        y -= 20
        if y < 100:
            c.showPage()
            y = 750

    # Assessment section
    y -= 40
    c.drawString(100, y, "=== Assessment Data ===")
    y -= 20
    for assess in assess_resp.get("value", []):
        props = assess.get("properties", {})
        c.drawString(100, y, f"- {assess['name']} | Status: {props.get('status', 'N/A')}")
        y -= 20
        if y < 100:
            c.showPage()
            y = 750

    c.save()
    buffer.seek(0)

    return StreamingResponse(buffer, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename=combined_report_{creds.migrate_project}.pdf"
    })
