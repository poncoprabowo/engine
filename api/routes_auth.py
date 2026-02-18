from fastapi import APIRouter, HTTPException, Depends, status, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from jose import jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from db.session import get_db
from api.deps import (
    SECRET_KEY, 
    ALGORITHM, 
    get_current_user, 
    superadmin_only,
    admin_only,
    operator_or_above,
    can_manage_users,
    can_manage_roles,
    can_reset_passwords,
    get_user_role_level,
    can_user_manage_target,
    get_role_hierarchy,
    ROLES
)

router = APIRouter(
    prefix="/api",
    tags=["Auth"]
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# =========================
# PYDANTIC MODELS
# =========================
class LoginRequest(BaseModel):
    username: str
    password: str

class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "viewer"

class UserUpdate(BaseModel):
    username: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None

class RoleAssignment(BaseModel):
    role: str

class BulkRoleUpdate(BaseModel):
    user_ids: List[int]
    role: str

class PasswordReset(BaseModel):
    new_password: Optional[str] = None

# =========================
# HELPER FUNCTIONS
# =========================
def convert_datetime_to_string(data):
    """Convert datetime objects in dict to ISO format strings"""
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if hasattr(value, 'isoformat'):
                result[key] = value.isoformat()
            elif isinstance(value, dict):
                result[key] = convert_datetime_to_string(value)
            elif isinstance(value, list):
                result[key] = [convert_datetime_to_string(item) for item in value]
            else:
                result[key] = value
        return result
    elif isinstance(data, list):
        return [convert_datetime_to_string(item) for item in data]
    else:
        return data

def verify_password(plain_password, hashed_password):
    """Verifikasi password dengan hash"""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False

def get_password_hash(password):
    """Hash password menggunakan bcrypt"""
    return pwd_context.hash(password)

def get_user_by_username(db, username: str):
    """Get user by username (include password_hash untuk verifikasi)"""
    try:
        user = db.execute(
            text("""
                SELECT id, username, password_hash, role, created_at
                FROM users 
                WHERE username = :username
            """),
            {"username": username}
        ).mappings().first()
        
        if user:
            return convert_datetime_to_string(dict(user))
        
        return None
    except Exception as e:
        print(f"Error getting user by username: {e}")
        return None

def get_user_by_id(db, user_id: int):
    """Get user by ID (tanpa password_hash)"""
    try:
        user = db.execute(
            text("""
                SELECT id, username, role, created_at
                FROM users 
                WHERE id = :user_id
            """),
            {"user_id": user_id}
        ).mappings().first()
        
        if user:
            return convert_datetime_to_string(dict(user))
        
        return None
    except Exception as e:
        print(f"Error getting user by id: {e}")
        return None

def get_user_with_password(db, user_id: int):
    """Get user with password hash (for superadmin)"""
    try:
        user = db.execute(
            text("""
                SELECT id, username, password_hash, role, created_at
                FROM users 
                WHERE id = :user_id
            """),
            {"user_id": user_id}
        ).mappings().first()
        
        if user:
            return convert_datetime_to_string(dict(user))
        
        return None
    except Exception as e:
        print(f"Error getting user with password: {e}")
        return None

# =========================
# CORS HELPER FUNCTION
# =========================
def add_cors_headers(response: JSONResponse):
    """Add CORS headers to response"""
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "POST, GET, PUT, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, Accept"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response

# =========================
# AUTH ENDPOINTS
# =========================
@router.post("/login")
async def login(data: LoginRequest, db=Depends(get_db), request: Request = None):
    """Login endpoint untuk semua user"""
    print(f"=== LOGIN ATTEMPT ===")
    print(f"Username: {data.username}")
    print(f"Password length: {len(data.password) if data.password else 0}")
    
    try:
        # Get user from database
        user = get_user_by_username(db, data.username)
        
        if not user:
            print(f"User {data.username} not found")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Username atau password salah"
            )
        
        print(f"User found: {user['username']}, role: {user.get('role')}")
        
        # Verify password
        if not verify_password(data.password, user["password_hash"]):
            print("Password verification failed")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Username atau password salah"
            )
        
        print("Password verified successfully")
        
        # Create JWT token
        payload = {
            "sub": user["username"],
            "id": user["id"],
            "role": user.get("role", "viewer"),
            "username": user["username"]
        }
        
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        
        # Remove password hash from response
        user_response = {
            "id": user["id"],
            "username": user["username"],
            "role": user.get("role", "viewer"),
            "created_at": user.get("created_at")
        }
        
        response_data = {
            "success": True,
            "access_token": token,
            "token_type": "bearer",
            "user": user_response
        }
        
        # Create JSONResponse and add CORS headers
        response = JSONResponse(content=response_data)
        response = add_cors_headers(response)
        
        print(f"Login successful for user: {user['username']}")
        return response
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        error_response = add_cors_headers(error_response)
        return error_response
    except Exception as e:
        print(f"Login error: {str(e)}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Internal server error: {str(e)}"}
        )
        error_response = add_cors_headers(error_response)
        return error_response

@router.get("/auth/me")
async def get_me(current_user: dict = Depends(get_current_user), db=Depends(get_db)):
    """Get current user info"""
    try:
        user = get_user_by_id(db, current_user["id"])
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        response = JSONResponse(content={
            "success": True,
            "user": user
        })
        return add_cors_headers(response)
    except Exception as e:
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# ROLE MANAGEMENT ENDPOINTS (SUPERADMIN ONLY)
# =========================
@router.get("/auth/roles")
async def get_available_roles(
    current_user: dict = Depends(superadmin_only)
):
    """Get all available roles (superadmin only)"""
    response = JSONResponse(content={
        "success": True,
        "roles": ROLES,
        "hierarchy": get_role_hierarchy()
    })
    return add_cors_headers(response)

@router.put("/auth/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role_data: RoleAssignment,
    db=Depends(get_db),
    current_user: dict = Depends(superadmin_only)
):
    """Update user role (superadmin only)"""
    try:
        # Check if user exists
        existing_user = get_user_by_id(db, user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        # Check if role is valid
        if role_data.role not in ROLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role tidak valid. Role yang tersedia: {list(ROLES.keys())}"
            )
        
        # Prevent changing own role (optional safety measure)
        if current_user["id"] == user_id and role_data.role != "superadmin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tidak dapat mengubah role sendiri menjadi non-superadmin"
            )
        
        # Update role
        db.execute(
            text("""
                UPDATE users 
                SET role = :role
                WHERE id = :user_id
            """),
            {
                "role": role_data.role,
                "user_id": user_id
            }
        )
        db.commit()
        
        # Get updated user
        updated_user = get_user_by_id(db, user_id)
        
        response = JSONResponse(content={
            "success": True,
            "message": f"Role berhasil diubah menjadi {role_data.role}",
            "user": updated_user
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error updating role: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

@router.post("/auth/users/bulk-role-update")
async def bulk_update_roles(
    bulk_data: BulkRoleUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(superadmin_only)
):
    """Bulk update user roles (superadmin only)"""
    try:
        # Check if role is valid
        if bulk_data.role not in ROLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role tidak valid. Role yang tersedia: {list(ROLES.keys())}"
            )
        
        updated_count = 0
        failed_updates = []
        
        for user_id in bulk_data.user_ids:
            try:
                # Skip if trying to change own role to non-superadmin
                if current_user["id"] == user_id and bulk_data.role != "superadmin":
                    failed_updates.append({
                        "user_id": user_id,
                        "reason": "Cannot change own role to non-superadmin"
                    })
                    continue
                
                # Update role
                result = db.execute(
                    text("""
                        UPDATE users 
                        SET role = :role
                        WHERE id = :user_id
                    """),
                    {
                        "role": bulk_data.role,
                        "user_id": user_id
                    }
                )
                
                if result.rowcount > 0:
                    updated_count += 1
                else:
                    failed_updates.append({
                        "user_id": user_id,
                        "reason": "User not found"
                    })
                    
            except Exception as e:
                failed_updates.append({
                    "user_id": user_id,
                    "reason": str(e)
                })
        
        db.commit()
        
        response = JSONResponse(content={
            "success": True,
            "message": f"Berhasil mengupdate {updated_count} user(s)",
            "updated_count": updated_count,
            "failed_updates": failed_updates
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error in bulk update: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# PASSWORD RESET ENDPOINTS
# =========================
@router.post("/auth/users/{user_id}/reset-password")
async def reset_user_password(
    user_id: int,
    password_data: PasswordReset,
    db=Depends(get_db),
    current_user: dict = Depends(can_reset_passwords)
):
    """Reset user password (superadmin & admin)"""
    try:
        # Check if user exists
        existing_user = get_user_by_id(db, user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        # Check permission hierarchy
        if not can_user_manage_target(current_user["role"], existing_user["role"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tidak memiliki izin untuk reset password user dengan role {existing_user['role']}"
            )
        
        # Generate random password if not provided
        import secrets
        import string
        
        new_password = password_data.new_password
        if not new_password:
            alphabet = string.ascii_letters + string.digits
            new_password = ''.join(secrets.choice(alphabet) for _ in range(12))
        
        # Hash new password
        hashed_password = get_password_hash(new_password)
        
        # Update password
        db.execute(
            text("""
                UPDATE users 
                SET password_hash = :password_hash
                WHERE id = :user_id
            """),
            {
                "password_hash": hashed_password,
                "user_id": user_id
            }
        )
        db.commit()
        
        # Log the action
        print(f"Password reset by {current_user['username']} for user {existing_user['username']}")
        
        response_data = {
            "success": True,
            "message": "Password berhasil direset",
            "user_id": user_id,
            "username": existing_user["username"],
        }
        
        # Only superadmin can see the new password
        if current_user["role"] == "superadmin":
            response_data["new_password"] = new_password
        
        response = JSONResponse(content=response_data)
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error resetting password: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# USER MANAGEMENT ENDPOINTS
# =========================
@router.get("/auth/users")
async def get_all_users(
    db=Depends(get_db),
    current_user: dict = Depends(operator_or_above)
):
    """Get all users with role-based filtering"""
    try:
        current_role = current_user["role"]
        
        # Build query based on user role
        if current_role == "superadmin":
            query = text("""
                SELECT id, username, role, created_at
                FROM users
                ORDER BY 
                    CASE 
                        WHEN role = 'superadmin' THEN 1
                        WHEN role = 'admin' THEN 2
                        WHEN role = 'operator' THEN 3
                        ELSE 4 
                    END,
                    username
            """)
        elif current_role == "admin":
            query = text("""
                SELECT id, username, role, created_at
                FROM users
                WHERE role != 'superadmin'
                ORDER BY 
                    CASE 
                        WHEN role = 'admin' THEN 1
                        WHEN role = 'operator' THEN 2
                        ELSE 3 
                    END,
                    username
            """)
        else:  # operator
            query = text("""
                SELECT id, username, role, created_at
                FROM users
                WHERE role IN ('admin', 'operator', 'viewer')
                ORDER BY 
                    CASE 
                        WHEN role = 'admin' THEN 1
                        WHEN role = 'operator' THEN 2
                        ELSE 3 
                    END,
                    username
            """)
        
        users = db.execute(query).mappings().all()
        
        # Convert all users to proper JSON format
        users_list = convert_datetime_to_string([dict(user) for user in users])
        
        response = JSONResponse(content={
            "success": True,
            "count": len(users_list),
            "current_user_role": current_role,
            "users": users_list
        })
        return add_cors_headers(response)
    except Exception as e:
        print(f"Error getting all users: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

@router.post("/auth/users")
async def create_user(
    user_data: UserCreate,
    db=Depends(get_db),
    current_user: dict = Depends(can_manage_users)
):
    """Create new user (admin & superadmin)"""
    try:
        print(f"Creating new user: {user_data.username} with role: {user_data.role}")
        
        # Check if current user can create this role
        current_role_level = get_user_role_level(current_user["role"])
        target_role_level = get_user_role_level(user_data.role)
        
        if target_role_level < current_role_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tidak dapat membuat user dengan role yang lebih tinggi"
            )
        
        # Check if username already exists
        existing_user = get_user_by_username(db, user_data.username)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username sudah digunakan"
            )
        
        # Check if role is valid
        if user_data.role not in ROLES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Role tidak valid. Role yang tersedia: {list(ROLES.keys())}"
            )
        
        # Hash password
        hashed_password = get_password_hash(user_data.password)
        
        # Insert new user
        result = db.execute(
            text("""
                INSERT INTO users (username, password_hash, role)
                VALUES (:username, :password_hash, :role)
                RETURNING id, username, role, created_at
            """),
            {
                "username": user_data.username,
                "password_hash": hashed_password,
                "role": user_data.role
            }
        )
        
        new_user = result.mappings().first()
        db.commit()
        
        # Convert datetime to string
        new_user_dict = convert_datetime_to_string(dict(new_user))
        
        print(f"User created successfully: {new_user_dict['username']} as {new_user_dict['role']}")
        
        response = JSONResponse(content={
            "success": True,
            "message": "User berhasil dibuat",
            "user": new_user_dict
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error creating user: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

@router.put("/auth/users/{user_id}")
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Update user with enhanced permission checks"""
    try:
        print(f"Updating user {user_id} with data: {user_data}")
        
        # Check if user exists
        existing_user = get_user_by_id(db, user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        # Check if user can update this target
        if current_user["id"] != user_id:
            if not can_user_manage_target(current_user["role"], existing_user["role"]):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Tidak memiliki izin untuk mengupdate user ini"
                )
        
        # Check role change restrictions
        if user_data.role:
            if current_user["role"] != "superadmin":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Hanya superadmin yang dapat mengubah role"
                )
            
            if user_data.role not in ROLES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Role tidak valid. Role yang tersedia: {list(ROLES.keys())}"
                )
        
        # Build update query
        update_fields = []
        params = {"user_id": user_id}
        
        if user_data.username:
            # Check if new username exists (excluding current user)
            username_check = db.execute(
                text("SELECT id FROM users WHERE username = :username AND id != :user_id"),
                {"username": user_data.username, "user_id": user_id}
            ).fetchone()
            
            if username_check:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username sudah digunakan"
                )
            
            update_fields.append("username = :username")
            params["username"] = user_data.username
        
        if user_data.password:
            # Permission check for password reset
            if current_user["id"] != user_id and current_user["role"] not in ["superadmin", "admin"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Hanya admin/superadmin yang dapat mengubah password orang lain"
                )
            
            hashed_password = get_password_hash(user_data.password)
            update_fields.append("password_hash = :password_hash")
            params["password_hash"] = hashed_password
        
        if user_data.role and current_user["role"] == "superadmin":
            update_fields.append("role = :role")
            params["role"] = user_data.role
        
        if not update_fields:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tidak ada data yang diupdate"
            )
        
        # Execute update
        query = f"""
            UPDATE users 
            SET {', '.join(update_fields)}
            WHERE id = :user_id
            RETURNING id, username, role, created_at
        """
        
        result = db.execute(text(query), params)
        updated_user = result.mappings().first()
        db.commit()
        
        # Convert datetime to string
        updated_user_dict = convert_datetime_to_string(dict(updated_user))
        
        print(f"User updated successfully: {updated_user_dict['username']}")
        
        response = JSONResponse(content={
            "success": True,
            "message": "User berhasil diupdate",
            "user": updated_user_dict
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error updating user: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

@router.delete("/auth/users/{user_id}")
async def delete_user(
    user_id: int,
    db=Depends(get_db),
    current_user: dict = Depends(can_manage_users)
):
    """Delete user with enhanced permission checks"""
    try:
        print(f"Attempting to delete user {user_id}")
        
        # Check if user exists
        existing_user = get_user_by_id(db, user_id)
        if not existing_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        # Prevent user from deleting themselves
        if current_user["id"] == user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tidak dapat menghapus akun sendiri"
            )
        
        # Check if current user can delete target user
        if not can_user_manage_target(current_user["role"], existing_user["role"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Tidak diizinkan menghapus user dengan role {existing_user['role']}"
            )
        
        # Delete user
        db.execute(
            text("DELETE FROM users WHERE id = :user_id"),
            {"user_id": user_id}
        )
        db.commit()
        
        print(f"User {user_id} deleted successfully by {current_user['username']}")
        
        response = JSONResponse(content={
            "success": True,
            "message": "User berhasil dihapus",
            "deleted_user": existing_user["username"]
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error deleting user: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# PERMISSION & ROLE INFO ENDPOINTS
# =========================
@router.get("/auth/permissions")
async def get_user_permissions(
    current_user: dict = Depends(get_current_user)
):
    """Get current user permissions"""
    role_data = ROLES.get(current_user["role"], {})
    
    response = JSONResponse(content={
        "success": True,
        "user": {
            "id": current_user["id"],
            "username": current_user["username"],
            "role": current_user["role"]
        },
        "role_info": role_data,
        "can_manage_roles": current_user["role"] == "superadmin",
        "can_manage_users": current_user["role"] in ["admin", "superadmin"],
        "can_reset_passwords": current_user["role"] in ["admin", "superadmin"],
        "hierarchy": get_role_hierarchy().get(current_user["role"], [])
    })
    return add_cors_headers(response)

@router.get("/auth/user/{user_id}/permissions")
async def get_specific_user_permissions(
    user_id: int,
    db=Depends(get_db),
    current_user: dict = Depends(admin_only)
):
    """Get permissions for a specific user (admin only)"""
    try:
        user = get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        role_data = ROLES.get(user["role"], {})
        
        response = JSONResponse(content={
            "success": True,
            "user": user,
            "role_info": role_data,
            "can_be_managed_by_current_user": can_user_manage_target(
                current_user["role"], user["role"]
            )
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# CHANGE OWN PASSWORD
# =========================
@router.post("/auth/change-password")
async def change_password(
    old_password: str,
    new_password: str,
    db=Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Change user's own password"""
    try:
        print(f"Changing password for user {current_user['username']}")
        
        # Get current user with password hash
        user = get_user_by_username(db, current_user["username"])
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User tidak ditemukan"
            )
        
        # Verify old password
        if not verify_password(old_password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password lama salah"
            )
        
        # Update password
        new_hashed_password = get_password_hash(new_password)
        
        db.execute(
            text("""
                UPDATE users 
                SET password_hash = :password_hash
                WHERE id = :user_id
            """),
            {
                "password_hash": new_hashed_password,
                "user_id": current_user["id"]
            }
        )
        db.commit()
        
        print("Password changed successfully")
        
        response = JSONResponse(content={
            "success": True,
            "message": "Password berhasil diubah"
        })
        return add_cors_headers(response)
        
    except HTTPException as he:
        error_response = JSONResponse(
            status_code=he.status_code,
            content={"success": False, "detail": he.detail}
        )
        return add_cors_headers(error_response)
    except Exception as e:
        db.rollback()
        print(f"Error changing password: {e}")
        error_response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"success": False, "detail": f"Database error: {str(e)}"}
        )
        return add_cors_headers(error_response)

# =========================
# DEBUG ENDPOINTS (FOR DEVELOPMENT)
# =========================
@router.get("/auth/debug/users")
async def debug_users(db=Depends(get_db)):
    """Debug endpoint to see all users (temporary)"""
    try:
        users = db.execute(
            text("""
                SELECT id, username, role, 
                       LEFT(password_hash, 30) as password_preview,
                       created_at
                FROM users
                ORDER BY id
            """)
        ).mappings().all()
        
        # Convert datetime to string
        users_list = convert_datetime_to_string([dict(user) for user in users])
        
        response = JSONResponse(content={
            "success": True,
            "users": users_list
        })
        return add_cors_headers(response)
    except Exception as e:
        error_response = JSONResponse(
            content={"success": False, "error": str(e)}
        )
        return add_cors_headers(error_response)

# =========================
# OPTIONS HANDLER FOR CORS
# =========================
@router.options("/{path:path}")
async def options_handler():
    """Handle OPTIONS requests for CORS preflight"""
    response = JSONResponse(content={})
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "POST, GET, PUT, DELETE, OPTIONS, PATCH"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, Accept, X-Requested-With"
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response

# =========================
# HEALTH CHECK ENDPOINT
# =========================
@router.get("/health")
@router.get("/")
async def health_check():
    """Health check endpoint"""
    response = JSONResponse(content={
        "status": "healthy",
        "service": "Authentication API",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "features": {
            "roles": ["superadmin", "admin", "operator", "viewer"],
            "auth_endpoints": [
                "/login (POST)",
                "/auth/me (GET)",
                "/auth/permissions (GET)"
            ],
            "user_management": [
                "/auth/users (GET, POST)",
                "/auth/users/{id} (GET, PUT, DELETE)"
            ],
            "role_management": [
                "/auth/roles (GET)",
                "/auth/users/{id}/role (PUT)",
                "/auth/users/bulk-role-update (POST)"
            ]
        }
    })
    return add_cors_headers(response)