# api/app.py - FIXED VERSION
import sys
import os
import datetime

# Fix Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

print("🔥🔥🔥 APP.PY LOADED — PIPELINE GUARDIAN 🔥🔥🔥")

app = FastAPI(
    title="Pipeline Guardian",
    docs_url="/docs",
    redoc_url="/redoc"
)

# =========================
# CORS
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Untuk development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# FIXED ROUTER LOADING
# =========================
print("\n📦 Loading routers...")

# Load auth router FIRST (karena ini yang bermasalah)
try:
    # Try absolute import
    import api.routes_auth
    app.include_router(api.routes_auth.router)
    print("✅ Auth router loaded from api.routes_auth")
except ImportError as e:
    print(f"❌ Import from api.routes_auth failed: {e}")
    
    try:
        # Try relative import
        from .routes_auth import router as auth_router
        app.include_router(auth_router)
        print("✅ Auth router loaded from .routes_auth")
    except ImportError as e2:
        print(f"❌ Relative import failed: {e2}")
        
        # Last resort: dynamic import
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "routes_auth", 
            os.path.join(os.path.dirname(__file__), "routes_auth.py")
        )
        if spec and spec.loader:
            routes_auth = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(routes_auth)
            app.include_router(routes_auth.router)
            print("✅ Auth router loaded dynamically")
        else:
            print("❌ Failed to load auth router")
            
            # Create minimal auth endpoint
            from fastapi import APIRouter
            fallback_router = APIRouter(prefix="/api/auth", tags=["Auth"])
            
            @fallback_router.get("/test")
            async def test():
                return {"message": "Fallback auth endpoint"}
                
            @fallback_router.post("/login")
            async def login():
                return {"error": "Auth router not properly loaded"}
                
            app.include_router(fallback_router)

# Try to load other routers
routers_to_load = [
    ("routes_pipeline", "/api/pipeline"),
    ("routes_incidents", "/api/incidents"),
    ("routes_nodes", "/api/nodes"),  # INI YANG DICARI FRONTEND
    ("routes_reports", "/api/reports"),
    ("routes_ingest", "/api/ingest"),
]

for router_name, prefix in routers_to_load:
    try:
        module_name = f"api.{router_name}"
        module = __import__(module_name, fromlist=["router"])
        router = getattr(module, "router", None)
        if router:
            app.include_router(router)
            print(f"✅ {router_name} loaded")
        else:
            print(f"⚠️  No router found in {router_name}")
    except ImportError:
        print(f"⚠️  Skipping {router_name} (not found)")

# =========================
# ROOT ENDPOINT
# =========================
@app.get("/")
async def root():
    return {
        "app": "Pipeline Guardian API",
        "status": "running",
        "version": "1.0.0",
        "endpoints": {
            "auth": {
                "login": "POST /api/auth/login",
                "test": "GET /api/auth/test"
            },
            "docs": "/docs",
            "health": "/health"
        }
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.datetime.now().isoformat()}

# =========================
# CATCH-ALL FOR /api/nodes
# =========================
from fastapi import APIRouter
nodes_fallback = APIRouter()

@nodes_fallback.get("/api/nodes")
async def get_nodes_fallback():
    return {
        "message": "Nodes endpoint placeholder",
        "nodes": [
            {"id": 1, "name": "Node 1", "status": "active"},
            {"id": 2, "name": "Node 2", "status": "active"}
        ]
    }

app.include_router(nodes_fallback)

print("\n🚀 Server ready!")