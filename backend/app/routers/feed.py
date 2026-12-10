"""Phase 4: Two-Channel Live Disaster Information Feed (Official & Community) + AI Moderation."""

from difflib import SequenceMatcher
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.core.security import (
    ROLE_AUTHORITY,
    ROLE_RESPONDER,
    get_current_user,
    require_roles,
)
from app.models.db_models import FeedPost, User

router = APIRouter(prefix="/api/v1/feed", tags=["Live Disaster Feed"])


class OfficialPostCreate(BaseModel):
    category: str = Field(..., min_length=2, max_length=60)
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=5, max_length=3000)
    region: str = Field(default="Chennai", min_length=2, max_length=120)
    zone: str = Field(..., min_length=2, max_length=120)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class CommunityPostCreate(BaseModel):
    category: str = Field(..., min_length=2, max_length=60)
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=5, max_length=3000)
    region: str = Field(default="Chennai", min_length=2, max_length=120)
    zone: str = Field(..., min_length=2, max_length=120)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lng: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    media_url: Optional[str] = Field(default=None, max_length=300)

    @field_validator("media_url")
    @classmethod
    def validate_safe_media_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        cleaned = value.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://") or cleaned.startswith("/uploads/")):
            raise ValueError("media_url must use http(s):// or /uploads/ path")
        return cleaned


class ModerationDecision(BaseModel):
    verification_status: str  # verified | disputed | pending
    notes: Optional[str] = Field(default=None, max_length=500)


def analyze_community_submission(db: Session, payload: CommunityPostCreate) -> dict:
    """
    Rule-based AI moderation pre-check:
    - Detects duplicate reports in the same zone
    - Checks coordinate plausibility (India bounding box sanity check)
    - Flags suspicious/sensational claims for human review
    - Scores urgency 1-5
    Never auto-verifies community posts as official emergency instructions.
    """
    notes = []
    is_duplicate = False
    verification_status = "pending"

    recent_posts = (
        db.query(FeedPost)
        .filter(FeedPost.channel == "community", FeedPost.zone == payload.zone)
        .order_by(FeedPost.created_at.desc())
        .limit(20)
        .all()
    )
    combined_new = f"{payload.title} {payload.content}".lower()
    for post in recent_posts:
        combined_old = f"{post.title} {post.content}".lower()
        similarity = SequenceMatcher(None, combined_new, combined_old).ratio()
        if similarity > 0.72:
            is_duplicate = True
            notes.append(f"Possible duplicate of post #{post.id} ({int(similarity * 100)}% match)")
            break

    if payload.lat is not None and payload.lng is not None:
        if not (6.0 <= payload.lat <= 38.0 and 68.0 <= payload.lng <= 98.0):
            verification_status = "disputed"
            notes.append("Location coordinates outside expected India service region")

    suspicious_terms = ["forward to 10", "miracle cure", "dam burst confirmed fake", "send money to personal"]
    if any(term in combined_new for term in suspicious_terms):
        verification_status = "disputed"
        notes.append("Flagged for potentially misleading or spam content")

    urgent_terms = ["trapped", "medical", "sos", "rising fast", "collapsed", "rescue", "oxygen", "child"]
    urgency_score = 2
    if any(t in combined_new for t in urgent_terms):
        urgency_score = 5
        notes.append("High urgency keywords detected — prioritized for human review")
    elif payload.category in ("road_closure", "flood_update"):
        urgency_score = 3

    if not notes:
        notes.append("Awaiting human moderator verification")

    return {
        "is_duplicate": is_duplicate,
        "verification_status": verification_status,
        "urgency_score": urgency_score,
        "ai_moderation_notes": "; ".join(notes),
    }


def serialize_post(p: FeedPost) -> dict:
    return {
        "id": p.id,
        "channel": p.channel,
        "category": p.category,
        "title": p.title,
        "content": p.content,
        "region": p.region,
        "zone": p.zone,
        "lat": p.lat,
        "lng": p.lng,
        "media_url": p.media_url,
        "author_name": p.author_name,
        "author_badge": p.author_badge,
        "verification_status": p.verification_status,
        "ai_moderation_notes": p.ai_moderation_notes,
        "urgency_score": p.urgency_score,
        "is_duplicate": p.is_duplicate,
        "is_simulated": p.is_simulated,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("")
def list_feed_posts(
    channel: Optional[str] = None,
    verification_status: Optional[str] = None,
    zone: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(FeedPost)
    if channel:
        query = query.filter(FeedPost.channel == channel)
    if verification_status:
        query = query.filter(FeedPost.verification_status == verification_status)
    if zone:
        query = query.filter(FeedPost.zone.ilike(f"%{zone}%"))

    posts = (
        query.order_by(FeedPost.urgency_score.desc(), FeedPost.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [serialize_post(p) for p in posts]


@router.post("/official", status_code=201)
def create_official_post(
    payload: OfficialPostCreate,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    badge = current_user.organization or "Verified Authority"
    post = FeedPost(
        channel="official",
        category=payload.category.strip(),
        title=payload.title.strip(),
        content=payload.content.strip(),
        region=payload.region.strip(),
        zone=payload.zone.strip(),
        lat=payload.lat,
        lng=payload.lng,
        author_id=current_user.id,
        author_name=current_user.name,
        author_badge=badge,
        verification_status="verified",
        ai_moderation_notes="Published by verified official account",
        urgency_score=4,
        is_simulated=True,
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    record_audit_log(
        db, current_user.id, current_user.role, "OFFICIAL_POST_PUBLISHED",
        "feed_post", str(post.id), f"Official update in {post.zone}: {post.title}",
    )
    return serialize_post(post)


@router.post("/community", status_code=201, dependencies=[Depends(rate_limit("community_post", 15, 60))])
def create_community_post(
    payload: CommunityPostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = analyze_community_submission(db, payload)
    post = FeedPost(
        channel="community",
        category=payload.category.strip(),
        title=payload.title.strip(),
        content=payload.content.strip(),
        region=payload.region.strip(),
        zone=payload.zone.strip(),
        lat=payload.lat,
        lng=payload.lng,
        media_url=payload.media_url,
        author_id=current_user.id,
        author_name=current_user.name,
        author_badge=None,
        verification_status=analysis["verification_status"],
        ai_moderation_notes=analysis["ai_moderation_notes"],
        urgency_score=analysis["urgency_score"],
        is_duplicate=analysis["is_duplicate"],
        is_simulated=True,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return serialize_post(post)


@router.patch("/{post_id}/moderate")
def moderate_post(
    post_id: int,
    payload: ModerationDecision,
    current_user: User = Depends(require_roles([ROLE_AUTHORITY, ROLE_RESPONDER])),
    db: Session = Depends(get_db),
):
    if payload.verification_status not in {"verified", "disputed", "pending"}:
        raise HTTPException(status_code=400, detail="Invalid verification_status")

    post = db.query(FeedPost).filter(FeedPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Feed post not found")

    post.verification_status = payload.verification_status
    if payload.notes:
        post.ai_moderation_notes = f"{post.ai_moderation_notes or ''} | Moderator ({current_user.name}): {payload.notes.strip()}".strip(" |")
    db.commit()
    db.refresh(post)

    record_audit_log(
        db, current_user.id, current_user.role, "FEED_POST_MODERATED",
        "feed_post", str(post.id), f"Set verification_status={post.verification_status}",
    )
    return serialize_post(post)
