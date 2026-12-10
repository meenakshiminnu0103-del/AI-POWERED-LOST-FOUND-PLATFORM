"""Authentication and profile routes."""
from fastapi import APIRouter, Depends, HTTPException, status

from backend.models.database import db_session, new_uuid, now_iso
from backend.models.schemas import (
    LoginRequest,
    PasswordRecoveryRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    mask_sensitive_id,
)
from backend.services.auth_service import (
    create_access_token,
    fetch_user_profile,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    with db_session() as conn:
        exists = conn.execute("SELECT id FROM profiles WHERE lower(email) = ?", (email,)).fetchone()
        if exists:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

        user_id = new_uuid()
        now = now_iso()
        # Public self-registration defaults to 'user'; staff/admin allowed only for demo/setup or promoted by admin
        assigned_role = "user"
        conn.execute(
            """
            INSERT INTO profiles (
              id, full_name, email, password_hash, phone, role, institution_id,
              department, student_or_staff_id_masked, is_suspended, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
            """,
            (
                user_id,
                payload.full_name.strip(),
                email,
                hash_password(payload.password),
                payload.phone,
                assigned_role,
                payload.institution_id or "11111111-1111-1111-1111-111111111111",
                payload.department,
                mask_sensitive_id(payload.student_or_staff_id),
                now,
                now,
            ),
        )

    profile = fetch_user_profile(user_id)
    token = create_access_token(user_id, assigned_role, email)
    return {"access_token": token, "token_type": "bearer", "user": profile}


@router.post("/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT id, email, password_hash, role, is_suspended FROM profiles WHERE lower(email) = ?",
            (email,),
        ).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    if row["is_suspended"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your account has been suspended.")

    profile = fetch_user_profile(row["id"])
    token = create_access_token(row["id"], row["role"], row["email"])
    return {"access_token": token, "token_type": "bearer", "user": profile}


@router.post("/recover-password")
def recover_password(payload: PasswordRecoveryRequest):
    # Never disclose whether an email exists; return generic safe confirmation
    return {
        "status": "ok",
        "message": f"If an account exists for {payload.email.strip().lower()}, password reset instructions have been queued.",
    }


@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    return user


@router.put("/me")
def update_me(payload: ProfileUpdateRequest, user: dict = Depends(get_current_user)):
    import json

    with db_session() as conn:
        conn.execute(
            """
            UPDATE profiles
            SET full_name = COALESCE(?, full_name),
                phone = COALESCE(?, phone),
                department = COALESCE(?, department),
                notification_preferences = COALESCE(?, notification_preferences),
                updated_at = ?
            WHERE id = ?
            """,
            (
                payload.full_name,
                payload.phone,
                payload.department,
                json.dumps(payload.notification_preferences) if payload.notification_preferences is not None else None,
                now_iso(),
                user["id"],
            ),
        )
    return fetch_user_profile(user["id"])


@router.get("/demo-accounts")
def list_demo_accounts():
    """Return clearly labelled campus demo quick-login credentials for demonstration."""
    return {
        "demo_password_hint": "Demo@1234",
        "accounts": [
            {"role": "user", "label": "Student (Lost Item Reporter)", "email": "student@northbridge.edu"},
            {"role": "user", "label": "Student (Found Item Reporter)", "email": "finder@northbridge.edu"},
            {"role": "staff", "label": "Organisation Staff (Security Desk)", "email": "staff@northbridge.edu"},
            {"role": "admin", "label": "Platform Administrator", "email": "admin@northbridge.edu"},
        ],
    }
