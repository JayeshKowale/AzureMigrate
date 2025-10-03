from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import azure_migrate
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(title="Azure Migrate Backend")

# Serve reports folder
os.makedirs("reports", exist_ok=True)
app.mount("/reports", StaticFiles(directory="reports"), name="reports")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(azure_migrate.router)

@app.get("/")
def root():
    return {"message": "Azure Migrate Backend Running"}
