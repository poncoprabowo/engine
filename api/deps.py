# api/deps.py
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login")

# GANTI DENGAN SECRET KEY YANG AMAN!
SECRET_KEY = "superadmin-secret-key-change-in-production-2024"
ALGORITHM = "HS256"

# =========================
# ROLE MANAGEMENT CONSTANTS
# =========================
ROLES = {
    "superadmin": {
        "level": 1,
        "description": "Full system access, can manage all roles and users",
        "permissions": ["*"]
    },
    "admin": {
        "level": 2,
        "description": "Manage users and content",
        "permissions": ["manage_users", "manage_content", "view_all"]
    },
    "operator": {
        "level": 3,
        "description": "Operational tasks",
        "permissions": ["manage_content", "view_all"]
    },
    "viewer": {
        "level": 4,
        "description": "Read-only access",
        "permissions": ["view_limited"]
    }
}

# =========================
# AUTHENTICATION FUNCTIONS
# =========================
def get_current_user(token: str = Depends(oauth2_scheme)):
    """Decode JWT token and get current user"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        user_id: int = payload.get("id")
        role: str = payload.get("role")
        
        if username is None or user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token tidak valid"
            )
        
        return {
            "username": username,
            "id": user_id,
            "role": role or "viewer"
        }
        
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token tidak valid atau sudah expired"
        )

# =========================
# ROLE-BASED DEPENDENCIES
# =========================
def admin_only(user=Depends(get_current_user)):
    """Hanya admin dan superadmin yang bisa akses"""
    if user.get("role") not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses hanya untuk administrator"
        )
    return user

def superadmin_only(user=Depends(get_current_user)):
    """Hanya superadmin yang bisa akses"""
    if user.get("role") != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses hanya untuk superadmin"
        )
    return user

def operator_or_above(user=Depends(get_current_user)):
    """Hanya operator, admin, dan superadmin yang bisa akses"""
    if user.get("role") not in ["operator", "admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Akses hanya untuk operator atau administrator"
        )
    return user

# =========================
# PERMISSION-BASED DEPENDENCIES
# =========================
def can_manage_users(user=Depends(get_current_user)):
    """Check if user can manage other users"""
    if user.get("role") not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tidak memiliki izin untuk mengelola user"
        )
    return user

def can_reset_passwords(user=Depends(get_current_user)):
    """Check if user can reset passwords"""
    if user.get("role") not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tidak memiliki izin untuk reset password"
        )
    return user

def can_manage_roles(user=Depends(get_current_user)):
    """Check if user can manage roles"""
    if user.get("role") != "superadmin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hanya superadmin yang dapat mengelola role"
        )
    return user

# =========================
# HELPER FUNCTIONS
# =========================
def get_user_role_level(role: str) -> int:
    """Get the level of a role (lower number = higher privilege)"""
    role_data = ROLES.get(role)
    return role_data.get("level", 99) if role_data else 99

def can_user_manage_target(current_role: str, target_role: str) -> bool:
    """Check if current user can manage target user based on roles"""
    if current_role == "superadmin":
        return True
    if current_role == "admin" and target_role in ["operator", "viewer"]:
        return True
    return False

def get_role_hierarchy() -> dict:
    """Get role hierarchy for frontend display"""
    return {
        "superadmin": ["superadmin", "admin", "operator", "viewer"],
        "admin": ["admin", "operator", "viewer"],
        "operator": ["operator", "viewer"],
        "viewer": ["viewer"]
    }

def check_permission(user_role: str, required_permission: str) -> bool:
    """Check if user has specific permission"""
    role_data = ROLES.get(user_role)
    if not role_data:
        return False
    
    permissions = role_data.get("permissions", [])
    if "*" in permissions:
        return True
    
    return required_permission in permissions