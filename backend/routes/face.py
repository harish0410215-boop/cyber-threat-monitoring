
import base64
import binascii
from datetime import timezone

import cv2
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import current_user
from ..database import ROOT, get_db
from ..models import FaceAlert, FaceProfile, User
from ..services.face_service import extract_face, train_recognizer, verify_face

router = APIRouter(prefix="/api/face", tags=["face"])
PHOTO_DIR = ROOT / "database" / "intruders"  # listed in .gitignore


def save_photo(alert_id: int, image: bytes):
    """Save only the cropped face of an unmatched attempt."""
    try:
        face = extract_face(image)
    except ValueError:
        return
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    ok, jpg = cv2.imencode(".jpg", face)
    if ok:
        (PHOTO_DIR / f"{alert_id}.jpg").write_bytes(jpg.tobytes())


def own_alert(alert_id: int, user: User, db: Session):
    alert = db.get(FaceAlert, alert_id)
    if not alert or alert.user_id != user.id:
        raise HTTPException(404, "Alert not found")
    return alert


class FaceRegistrationRequest(BaseModel):
    images: list[str] = Field(min_length=10, max_length=20)


def decode_image(value: str) -> bytes:
    if "," in value and value.startswith("data:"):
        value = value.split(",", 1)[1]

    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "Invalid image data")


@router.post("/register")
def register_face(
    body: FaceRegistrationRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    faces = []

    try:
        for image_data in body.images:
            faces.append(extract_face(decode_image(image_data)))

        model_data = train_recognizer(faces)

    except ValueError as exc:
        raise HTTPException(400, str(exc))

    profile = db.query(FaceProfile).filter(
        FaceProfile.user_id == user.id
    ).first()

    if profile:
        profile.model_data = model_data
        profile.is_active = True
    else:
        profile = FaceProfile(
            user_id=user.id,
            model_data=model_data,
            is_active=True,
        )
        db.add(profile)

    db.commit()

    return {"message": "Face registration successful", "registered": True}


@router.get("/status")
def face_status(
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(FaceProfile).filter(
        FaceProfile.user_id == user.id,
        FaceProfile.is_active == True,
    ).first()

    return {"registered": profile is not None}


class FaceVerifyRequest(BaseModel):
    images: list[str] = Field(min_length=5, max_length=5)


@router.post("/verify")
def verify(
    body: FaceVerifyRequest,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(FaceProfile).filter(
        FaceProfile.user_id == user.id,
        FaceProfile.is_active == True,
    ).first()
    if not profile:
        raise HTTPException(409, "Register your face first")

    results = []
    unknown = None  # first frame that did not match
    for image_data in body.images:
        try:
            image = decode_image(image_data)
            results.append(verify_face(profile.model_data, image))
            if unknown is None and not results[-1]["matched"]:
                unknown = image
        except ValueError:
            continue  # no face, or more than one, in this frame

    if len(results) < 3:
        raise HTTPException(400, "Face not clear. Keep exactly one face in view")

    matched = sum(r["matched"] for r in results) > len(results) / 2
    distance = sorted(r["confidence"] for r in results)[len(results) // 2]
    if not matched:
        alert = FaceAlert(user_id=user.id, distance=distance)
        db.add(alert)
        db.commit()
        if unknown:
            save_photo(alert.id, unknown)
    return {"matched": matched, "distance": distance}


@router.get("/alerts")
def face_alerts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = (db.query(FaceAlert).filter(FaceAlert.user_id == user.id)
            .order_by(FaceAlert.id.desc()).limit(20))
    return [{"id": a.id, "distance": a.distance,
             "photo": (PHOTO_DIR / f"{a.id}.jpg").exists(),
             "time": a.created_at.replace(tzinfo=timezone.utc).isoformat()} for a in rows]


@router.get("/alerts/{alert_id}/photo")
def alert_photo(alert_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    own_alert(alert_id, user, db)
    path = PHOTO_DIR / f"{alert_id}.jpg"
    if not path.exists():
        raise HTTPException(404, "No photo")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.delete("/alerts/{alert_id}")
def delete_alert(alert_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own_alert(alert_id, user, db))
    (PHOTO_DIR / f"{alert_id}.jpg").unlink(missing_ok=True)
    db.commit()
    return {"deleted": True}
