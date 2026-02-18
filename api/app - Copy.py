from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
print("🔥🔥🔥 APP.PY LOADED — PIPELINE GUARDIAN 🔥🔥🔥")

app = FastAPI(title="Pipeline Guardian")

# =========================
# CORS (WAJIB DI ATAS)
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://103.119.60.215:5050",
        "http://localhost:5050",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# ROUTERS (SETELAH app dibuat)
# =========================
from .routes_auth import router as auth_router
from .routes_pipeline import router as pipeline_router
from .routes_incidents import router as incidents_router
from .routes_nodes import router as nodes_router
from .routes_reports import router as reports_router
from .routes_ingest import router as ingest_router

app.include_router(auth_router)
app.include_router(pipeline_router)
app.include_router(incidents_router)
app.include_router(nodes_router)
app.include_router(reports_router)
app.include_router(ingest_router)
