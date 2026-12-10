"""Pydantic schemas and privacy-preserving data mappers."""
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

ITEM_CATEGORIES = [
    "Identification cards",
    "Mobile phones",
    "Laptops",
    "Wallets",
    "Bags",
    "Books",
    "Watches",
    "Jewellery",
    "Electronic devices",
    "Clothing",
    "Personal accessories",
    "Other",
]

RECOVERY_STATUSES = [
    "Match Found",
    "Verification Pending",
    "Under Review",
    "Ownership Verified",
    "Collection Scheduled",
    "Recovered",
    "Rejected",
]


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=4, max_length=180)
    password: str = Field(min_length=6, max_length=128)
    phone: Optional[str] = None
    role: Literal["user", "staff", "admin"] = "user"
    department: Optional[str] = None
    student_or_staff_id: Optional[str] = None
    institution_id: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class PasswordRecoveryRequest(BaseModel):
    email: str


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    notification_preferences: Optional[dict[str, Any]] = None


class LostItemCreateRequest(BaseModel):
    item_name: str = Field(min_length=2, max_length=140)
    category: str
    description: str = Field(min_length=5, max_length=2000)
    lost_date: str
    approximate_time: Optional[str] = None
    lost_location: str = Field(min_length=2, max_length=200)
    institution_or_event: str = Field(min_length=2, max_length=200)
    colour: Optional[str] = None
    brand: Optional[str] = None
    distinguishing_features: Optional[str] = None
    private_identifying_details: Optional[str] = None
    additional_details: Optional[str] = None
    contact_preference: Literal["in_app", "email", "phone"] = "in_app"
    image_base64: Optional[str] = None
    image_filename: Optional[str] = None
    image_mime_type: Optional[str] = None
    allow_duplicate: bool = False


class FoundItemCreateRequest(BaseModel):
    item_name: str = Field(min_length=2, max_length=140)
    category: str
    description: str = Field(min_length=5, max_length=2000)
    found_date: str
    approximate_time: Optional[str] = None
    found_location: str = Field(min_length=2, max_length=200)
    institution_or_event: str = Field(min_length=2, max_length=200)
    colour: Optional[str] = None
    brand: Optional[str] = None
    distinguishing_features: Optional[str] = None
    private_identifying_details: Optional[str] = None
    current_item_status: Literal[
        "held_by_finder", "submitted_to_desk", "in_security_custody", "returned"
    ] = "held_by_finder"
    handover_location: Optional[str] = None
    image_base64: Optional[str] = None
    image_filename: Optional[str] = None
    image_mime_type: Optional[str] = None
    allow_duplicate: bool = False


class VerificationAnswerItem(BaseModel):
    question_id: str
    answer_text: str = Field(min_length=1, max_length=600)


class VerificationSubmitRequest(BaseModel):
    answers: list[VerificationAnswerItem]


class RecoveryScheduleRequest(BaseModel):
    scheduled_date: str
    scheduled_time_slot: str
    collection_location: str
    notes: Optional[str] = None


class AdminDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected", "escalated", "removed", "needs_info"]
    reason: str = Field(min_length=3, max_length=500)


class MatchingWeightsUpdate(BaseModel):
    image: float = Field(ge=0.0, le=1.0)
    description: float = Field(ge=0.0, le=1.0)
    category: float = Field(ge=0.0, le=1.0)
    location: float = Field(ge=0.0, le=1.0)
    time: float = Field(ge=0.0, le=1.0)


def mask_sensitive_id(raw_id: Optional[str]) -> Optional[str]:
    if not raw_id:
        return None
    cleaned = raw_id.strip()
    if len(cleaned) <= 4:
        return "*" * len(cleaned)
    return f"{'*' * (len(cleaned) - 4)}{cleaned[-4:]}"


def sanitize_item_public(item: dict[str, Any], viewer_id: Optional[str], viewer_role: Optional[str]) -> dict[str, Any]:
    """Never expose private_identifying_details or reporter PII publicly."""
    is_privileged = viewer_role in ("admin", "staff") or (viewer_id and viewer_id == item.get("user_id"))
    sanitized = dict(item)
    if not is_privileged:
        sanitized.pop("private_identifying_details", None)
        sanitized.pop("additional_details", None)
        sanitized.pop("contact_preference", None)
    return sanitized
