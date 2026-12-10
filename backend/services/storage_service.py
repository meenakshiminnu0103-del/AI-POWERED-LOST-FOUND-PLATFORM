"""Validated file upload storage and campus demo SVG asset generator."""
import base64
import re
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, status

from backend.config import settings
from backend.models.database import new_uuid

EXT_BY_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
}


def save_base64_image(
    data_url_or_b64: str,
    mime_type: Optional[str] = None,
    original_filename: Optional[str] = None,
) -> dict[str, object]:
    """Validate MIME type and size (<=5MB), then persist under backend/uploads."""
    raw_b64 = data_url_or_b64.strip()
    detected_mime = mime_type or "image/png"

    if raw_b64.startswith("data:"):
        match = re.match(r"^data:([^;]+);base64,(.+)$", raw_b64, re.DOTALL)
        if not match:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Malformed image data URL")
        detected_mime = match.group(1).lower()
        raw_b64 = match.group(2)

    if detected_mime not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported image format '{detected_mime}'. Allowed: JPEG, PNG, WEBP, SVG.",
        )

    try:
        binary = base64.b64decode(raw_b64, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid base64 image payload") from exc

    if len(binary) == 0 or len(binary) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be between 1 byte and 5 MB.",
        )

    ext = EXT_BY_MIME.get(detected_mime, ".png")
    filename = f"{new_uuid()}{ext}"
    target_path = settings.UPLOAD_DIR / filename
    target_path.write_bytes(binary)

    return {
        "storage_path": f"uploads/{filename}",
        "public_url": f"/uploads/{filename}",
        "mime_type": detected_mime,
        "file_size_bytes": len(binary),
        "raw_bytes": binary,
    }


def _svg_card(title: str, subtitle: str, bg_start: str, bg_end: str, icon_svg: str, badge: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="440" viewBox="0 0 640 440">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_start}"/>
      <stop offset="100%" stop-color="{bg_end}"/>
    </linearGradient>
    <filter id="shadow" x="-10%" y="-10%" width="120%" height="120%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#0f172a" flood-opacity="0.28"/>
    </filter>
  </defs>
  <rect width="640" height="440" rx="24" fill="url(#bg)"/>
  <circle cx="540" cy="80" r="110" fill="#ffffff" fill-opacity="0.06"/>
  <circle cx="90" cy="370" r="90" fill="#7c3aed" fill-opacity="0.16"/>
  <rect x="32" y="28" width="160" height="32" rx="16" fill="#ffffff" fill-opacity="0.14"/>
  <text x="112" y="49" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="13" font-weight="700" fill="#f8fafc">{badge}</text>
  <g filter="url(#shadow)">{icon_svg}</g>
  <text x="320" y="366" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="22" font-weight="700" fill="#ffffff">{title}</text>
  <text x="320" y="396" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="14" fill="#cbd5e1">{subtitle}</text>
</svg>"""


def ensure_demo_images() -> dict[str, str]:
    """Generate crisp, realistic SVG item illustrations for the college campus demo."""
    demo_dir = settings.UPLOAD_DIR / "demo"
    demo_dir.mkdir(parents=True, exist_ok=True)

    specs = {
        "lost-backpack.svg": _svg_card(
            "Black Campus Backpack",
            "Matte black nylon • Blue enamel keychain on zipper",
            "#1e1b4b", "#312e81",
            '<rect x="235" y="105" width="170" height="195" rx="34" fill="#1e293b" stroke="#64748b" stroke-width="4"/>'
            '<path d="M275 105 C275 75, 365 75, 365 105" fill="none" stroke="#94a3b8" stroke-width="8" stroke-linecap="round"/>'
            '<rect x="260" y="185" width="120" height="82" rx="16" fill="#0f172a" stroke="#475569" stroke-width="3"/>'
            '<circle cx="408" cy="212" r="16" fill="#3b82f6" stroke="#bfdbfe" stroke-width="3"/>'
            '<rect x="403" y="188" width="10" height="14" rx="4" fill="#93c5fd"/>',
            "LOST REPORT IMG",
        ),
        "found-bag.svg": _svg_card(
            "Black School Bag (Found)",
            "Library entrance bench • Blue keychain attached",
            "#0f172a", "#1e293b",
            '<rect x="238" y="110" width="164" height="188" rx="30" fill="#111827" stroke="#475569" stroke-width="4"/>'
            '<path d="M278 110 C278 82, 362 82, 362 110" fill="none" stroke="#94a3b8" stroke-width="8" stroke-linecap="round"/>'
            '<rect x="262" y="190" width="116" height="78" rx="14" fill="#1e293b" stroke="#64748b" stroke-width="2"/>'
            '<circle cx="404" cy="214" r="15" fill="#2563eb" stroke="#dbeafe" stroke-width="3"/>',
            "FOUND REPORT IMG",
        ),
        "lost-id-card.svg": _svg_card(
            "Student ID Card (Masked)",
            "Northbridge University • Lanyard slot • Digits redacted",
            "#311042", "#1e1b4b",
            '<rect x="195" y="125" width="250" height="160" rx="16" fill="#f8fafc" stroke="#a78bfa" stroke-width="4"/>'
            '<rect x="195" y="125" width="250" height="38" rx="12" fill="#4c1d95"/>'
            '<rect x="218" y="180" width="64" height="78" rx="8" fill="#cbd5e1"/>'
            '<circle cx="250" cy="208" r="15" fill="#64748b"/>'
            '<rect x="300" y="186" width="120" height="14" rx="4" fill="#334155"/>'
            '<rect x="300" y="212" width="95" height="12" rx="4" fill="#94a3b8"/>'
            '<rect x="300" y="236" width="110" height="14" rx="4" fill="#1e293b"/>'
            '<text x="355" y="247" text-anchor="middle" font-family="monospace" font-size="11" fill="#f8fafc">****-8421</text>',
            "REDACTED PREVIEW",
        ),
        "found-id-card.svg": _svg_card(
            "College ID Card (Masked)",
            "Turned in at Science Block • Sensitive number hidden",
            "#1e293b", "#3b0764",
            '<rect x="195" y="125" width="250" height="160" rx="16" fill="#f1f5f9" stroke="#c4b5fd" stroke-width="4"/>'
            '<rect x="195" y="125" width="250" height="38" rx="12" fill="#5b21b6"/>'
            '<rect x="218" y="180" width="64" height="78" rx="8" fill="#cbd5e1"/>'
            '<circle cx="250" cy="208" r="15" fill="#475569"/>'
            '<rect x="300" y="186" width="120" height="14" rx="4" fill="#1e293b"/>'
            '<rect x="300" y="212" width="90" height="12" rx="4" fill="#94a3b8"/>'
            '<rect x="300" y="236" width="110" height="14" rx="4" fill="#0f172a"/>'
            '<text x="355" y="247" text-anchor="middle" font-family="monospace" font-size="11" fill="#f8fafc">PRIVACY LOCKED</text>',
            "FOUND • MASKED",
        ),
        "lost-bottle.svg": _svg_card(
            "Blue Insulated Water Bottle",
            "Cobalt blue steel • Small geometric mountain sticker",
            "#0c4a6e", "#1e1b4b",
            '<rect x="275" y="122" width="90" height="184" rx="22" fill="#2563eb" stroke="#93c5fd" stroke-width="4"/>'
            '<rect x="292" y="96" width="56" height="28" rx="8" fill="#0f172a" stroke="#64748b" stroke-width="3"/>'
            '<polygon points="320,186 296,226 344,226" fill="#f8fafc" fill-opacity="0.88"/>',
            "LOST REPORT IMG",
        ),
        "found-bottle.svg": _svg_card(
            "Blue Metal Bottle (Found)",
            "Sports Complex bleachers • Matte cobalt finish",
            "#0f172a", "#1d4ed8",
            '<rect x="276" y="124" width="88" height="180" rx="20" fill="#1d4ed8" stroke="#bfdbfe" stroke-width="4"/>'
            '<rect x="293" y="98" width="54" height="28" rx="8" fill="#1e293b"/>'
            '<polygon points="320,190 299,226 341,226" fill="#e2e8f0" fill-opacity="0.85"/>',
            "FOUND REPORT IMG",
        ),
        "lost-earbuds.svg": _svg_card(
            "Wireless Earbuds in Case",
            "White charging case • Purple silicone sleeve",
            "#2e1065", "#0f172a",
            '<rect x="245" y="135" width="150" height="135" rx="34" fill="#7c3aed" stroke="#ddd6fe" stroke-width="4"/>'
            '<rect x="257" y="147" width="126" height="111" rx="26" fill="#f8fafc"/>'
            '<line x1="257" y1="194" x2="383" y2="194" stroke="#cbd5e1" stroke-width="4"/>'
            '<circle cx="320" cy="218" r="7" fill="#22c55e"/>',
            "LOST REPORT IMG",
        ),
        "found-earbuds.svg": _svg_card(
            "Earbuds Charging Case",
            "Cafeteria table 7 • Purple protective cover",
            "#1e1b4b", "#4c1d95",
            '<rect x="248" y="138" width="144" height="130" rx="32" fill="#6d28d9" stroke="#c4b5fd" stroke-width="4"/>'
            '<rect x="260" y="150" width="120" height="106" rx="24" fill="#f1f5f9"/>'
            '<line x1="260" y1="194" x2="380" y2="194" stroke="#94a3b8" stroke-width="4"/>'
            '<circle cx="320" cy="218" r="6" fill="#10b981"/>',
            "FOUND REPORT IMG",
        ),
        "lost-notebook.svg": _svg_card(
            "Mathematics Spiral Notebook",
            "Grid cover • Handwritten Calculus III notes inside",
            "#1e293b", "#312e81",
            '<rect x="235" y="108" width="170" height="205" rx="12" fill="#4f46e5" stroke="#c7d2fe" stroke-width="4"/>'
            '<rect x="265" y="142" width="115" height="44" rx="6" fill="#f8fafc"/>'
            '<text x="322" y="169" text-anchor="middle" font-family="Inter, Arial, sans-serif" font-size="14" font-weight="700" fill="#1e1b4b">MATH 301</text>',
            "LOST REPORT IMG",
        ),
        "found-notebook.svg": _svg_card(
            "Spiral Notebook (Found)",
            "Lecture Hall B-204 • Indigo cover with formula sheets",
            "#0f172a", "#3730a3",
            '<rect x="238" y="112" width="164" height="198" rx="12" fill="#4338ca" stroke="#a5b4fc" stroke-width="4"/>'
            '<rect x="268" y="145" width="108" height="42" rx="6" fill="#f1f5f9"/>',
            "FOUND REPORT IMG",
        ),
        "lost-phone.svg": _svg_card(
            "Smartphone (Midnight Navy)",
            "6.1-inch OLED • Clear bumper case • Locked screen",
            "#0f172a", "#1e1b4b",
            '<rect x="260" y="102" width="120" height="216" rx="22" fill="#0f172a" stroke="#8b5cf6" stroke-width="4"/>'
            '<rect x="270" y="116" width="100" height="186" rx="14" fill="#1e293b"/>'
            '<circle cx="320" cy="126" r="4" fill="#64748b"/>',
            "LOST REPORT IMG",
        ),
        "found-phone.svg": _svg_card(
            "Electronic Device / Phone",
            "Campus shuttle stop • Held at Security Desk",
            "#111827", "#312e81",
            '<rect x="262" y="106" width="116" height="210" rx="20" fill="#1e293b" stroke="#a78bfa" stroke-width="4"/>'
            '<rect x="272" y="120" width="96" height="180" rx="12" fill="#0f172a"/>'
            '<circle cx="320" cy="130" r="4" fill="#94a3b8"/>',
            "FOUND • SECURED",
        ),
    }

    urls: dict[str, str] = {}
    for fname, content in specs.items():
        fpath: Path = demo_dir / fname
        if not fpath.exists():
            fpath.write_text(content, encoding="utf-8")
        urls[fname] = f"/uploads/demo/{fname}"
    return urls
