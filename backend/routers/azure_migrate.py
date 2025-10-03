from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import uuid, os, requests

from utils.report_generator import generate_pdf_report

router = APIRouter(prefix="/azure", tags=["Azure Migrate"])

# Input schema
class AzureAuth(BaseModel):
    tenantId: str
    clientId: str
    clientSecret: str
    subscriptionId: str
    resourceGroup: str
    projectName: str


# Get Azure Access Token
def get_access_token(tenant_id, client_id, client_secret):
    url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "https://management.azure.com/.default"
    }
    resp = requests.post(url, data=payload)
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail=f"Azure Auth Failed: {resp.text}")
    return resp.json()["access_token"]


# -------------------------------
# Discovery Endpoint
# -------------------------------
@router.post("/discovery")
def run_discovery(auth: AzureAuth):
    token = get_access_token(auth.tenantId, auth.clientId, auth.clientSecret)
    headers = {"Authorization": f"Bearer {token}"}

    # Azure Migrate REST API: list discovered machines
    url = f"https://management.azure.com/subscriptions/{auth.subscriptionId}/resourceGroups/{auth.resourceGroup}/providers/Microsoft.Migrate/migrateProjects/{auth.projectName}/machines?api-version=2023-01-01"
    resp = requests.get(url, headers=headers)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Failed to fetch discovery data: {resp.text}")

    discovery_data = resp.json().get("value", [])

    # Simplify data for PDF
    report_data = []
    for vm in discovery_data:
        props = vm.get("properties", {})
        report_data.append({
            "Name": vm.get("name", "N/A"),
            "Type": vm.get("type", "N/A"),
            "OS": props.get("osType", "N/A"),
            "Size": props.get("vmSize", "N/A"),
        })

    # Generate PDF
    os.makedirs("reports", exist_ok=True)
    report_id = str(uuid.uuid4())
    report_path = f"reports/discovery_{report_id}.pdf"
    generate_pdf_report(report_path, f"Azure Migrate Discovery Report - {auth.projectName}", report_data)

    return {"status": "success", "report_url": f"http://localhost:8000/{report_path}"}


# -------------------------------
# Assessment Endpoint
# -------------------------------
@router.post("/assessment")
def run_assessment(auth: AzureAuth):
    token = get_access_token(auth.tenantId, auth.clientId, auth.clientSecret)
    headers = {"Authorization": f"Bearer {token}"}

    # Azure Migrate REST API: list assessments
    url = f"https://management.azure.com/subscriptions/{auth.subscriptionId}/resourceGroups/{auth.resourceGroup}/providers/Microsoft.Migrate/migrateProjects/{auth.projectName}/assessments?api-version=2023-01-01"
    resp = requests.get(url, headers=headers)

    if resp.status_code != 200:
        raise HTTPException(status_code=500, detail=f"Failed to fetch assessment data: {resp.text}")

    assessment_data = resp.json().get("value", [])

    # Simplify data for PDF
    report_data = []
    for a in assessment_data:
        props = a.get("properties", {})
        report_data.append({
            "Name": a.get("name", "N/A"),
            "Status": props.get("status", "N/A"),
            "Summary": props.get("summary", "N/A")
        })

    # Generate PDF
    os.makedirs("reports", exist_ok=True)
    report_id = str(uuid.uuid4())
    report_path = f"reports/assessment_{report_id}.pdf"
    generate_pdf_report(report_path, f"Azure Migrate Assessment Report - {auth.projectName}", report_data)

    return {"status": "success", "report_url": f"http://localhost:8000/{report_path}"}
