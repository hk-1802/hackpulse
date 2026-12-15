import os, hashlib, secrets, uuid
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, Depends, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, Response
from pydantic import BaseModel, EmailStr, Field, HttpUrl, field_validator
from sqlalchemy.orm import Session, load_only
from sqlalchemy import func, case, cast, literal, select, String, text, inspect, Text as SQLText
from sqlalchemy.exc import IntegrityError
from .database import Base, engine, get_db
from .models import User, Hackathon, Engagement, HackathonInterest
from .security import hash_password, verify_password, create_token, get_current_user, get_optional_user, require_roles

PUBLIC_EVENT_CACHE = "public, max-age=15, s-maxage=30, stale-while-revalidate=30"
INTEREST_COLUMNS = {
    "student_unique_id": "VARCHAR(120)",
    "department": "VARCHAR(100) NOT NULL DEFAULT ''",
    "year": "VARCHAR(30) NOT NULL DEFAULT ''",
}


def postgres_schema_ready(connection):
    columns = connection.execute(text("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name IN ('users', 'hackathons', 'engagements', 'hackathon_interests')
    """))
    types = {(table, column): data_type for table, column, data_type in columns}
    return (
        all((table, "id") in types for table in Base.metadata.tables)
        and all(("hackathon_interests", column) in types for column in INTEREST_COLUMNS)
        and types.get(("hackathons", "poster_url")) == "text"
    )


def initialize_schema():
    with engine.begin() as connection:
        postgres = connection.dialect.name == "postgresql"
        if postgres:
            if postgres_schema_ready(connection):
                return
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext('hackpulse_schema'))"))
        Base.metadata.create_all(bind=connection)
        inspector = inspect(connection)
        existing = {column["name"] for column in inspector.get_columns("hackathon_interests")}
        for name, column_type in INTEREST_COLUMNS.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE hackathon_interests ADD COLUMN {name} {column_type}"))
        if postgres:
            columns = {column["name"]: column["type"] for column in inspector.get_columns("hackathons")}
            if "poster_url" in columns and not isinstance(columns["poster_url"], SQLText):
                connection.execute(text("ALTER TABLE hackathons ALTER COLUMN poster_url TYPE TEXT"))


initialize_schema()
app = FastAPI(title="HackPulse API", version="1.0.0", description="College hackathon discovery and broadcasting platform")
origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if origin.strip()]
if "capacitor://localhost" not in origins:
    origins.append("capacitor://localhost")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str = "student"
    department: str | None = None
    year: str | None = None
    organisation: str | None = None
    analytics_consent: bool = False
class InterestIn(BaseModel):
    student_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(pattern=r"^\d{10}$")
    student_unique_id: str = Field(min_length=8, max_length=8, pattern=r"^E(?:01|02|03|05|06)[0-9]{5}$")
    department: str = Field(min_length=2, max_length=100)
    year: str = Field(min_length=1, max_length=30)
    consent: bool

    @field_validator("student_unique_id", mode="before")
    @classmethod
    def normalize_student_unique_id(cls, value):
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("department", "year", mode="before")
    @classmethod
    def strip_student_details(cls, value):
        return value.strip() if isinstance(value, str) else value
class LoginIn(BaseModel):
    email: EmailStr
    password: str
class AdminCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
class AdminPasswordUpdateIn(BaseModel):
    password: str = Field(min_length=8, max_length=128)
class AdminDeleteIn(BaseModel):
    password: str
    confirmation: str = Field(pattern="^DELETE$")
class HackathonIn(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str
    category: str = "General"
    poster_url: str | None = Field(default=None, max_length=2_800_000)
    organiser_name: str
    event_date: str | None = None
    deadline: str | None = None
    mode: str = "Offline"
    venue: str | None = None
    eligibility: str | None = None
    team_size: str | None = None
    prize: str | None = None
    registration_url: HttpUrl

    @field_validator("poster_url")
    @classmethod
    def validate_poster(cls, value):
        if value is None or not value.startswith("data:"):
            return value
        header, separator, encoded = value.partition(",")
        if not separator or not header.startswith("data:image/") or ";base64" not in header:
            raise ValueError("Upload a valid image")
        import base64, binascii
        try:
            size = len(base64.b64decode(encoded, validate=True))
        except (binascii.Error, ValueError):
            raise ValueError("Upload a valid image")
        if size > 2 * 1024 * 1024:
            raise ValueError("Image must be 2 MB or smaller")
        return value


def user_out(u):
    return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,"department":u.department,"year":u.year,"organisation":u.organisation,"analytics_consent":u.analytics_consent}
def hack_out(h, db, include_stats=False, include_poster=True):
    data = {"id":h.id,"title":h.title,"description":h.description,"category":h.category,"poster_url":h.poster_url if include_poster else None,"organiser_name":h.organiser_name,"event_date":h.event_date,"deadline":h.deadline,"mode":h.mode,"venue":h.venue,"eligibility":h.eligibility,"team_size":h.team_size,"prize":h.prize,"registration_url":h.registration_url,"status":h.status,"owner_id":h.owner_id}
    if include_stats:
        rows = db.query(Engagement.event_type, func.count(Engagement.id)).filter(Engagement.hackathon_id==h.id).group_by(Engagement.event_type).all()
        stats = dict(rows); data["views"] = stats.get("view",0); data["link_clicks"] = stats.get("click",0)
    return data

def public_poster_url_expression():
    data_image_url = literal("/api/hackathons/") + cast(Hackathon.id, String) + literal("/poster")
    return case((Hackathon.poster_url.like("data:image/%"), data_image_url), else_=Hackathon.poster_url)

def hack_card_out(h, poster_url):
    return {"id":h.id,"title":h.title,"description":(h.description or "")[:120],"category":h.category,"poster_url":poster_url,"organiser_name":h.organiser_name,"event_date":h.event_date,"deadline":h.deadline,"mode":h.mode}

def verify_interest_access(hackathon_id, token, db):
    if not token:
        raise HTTPException(403, "Submit the student details form to view this hackathon")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    interest = db.query(HackathonInterest.id).filter_by(hackathon_id=hackathon_id, access_token_hash=token_hash).first()
    if not interest:
        raise HTTPException(403, "Student details are required to view this hackathon")
    return interest

def lock_hackathon_student_id(db, hackathon_id, student_unique_id):
    if db.bind.dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(:hackathon_id, hashtext(:student_unique_id))"), {"hackathon_id":hackathon_id,"student_unique_id":student_unique_id})

@app.get("/api/health")
def health(): return {"status":"ok","service":"HackPulse API"}

@app.post("/api/auth/register")
def register():
    raise HTTPException(403, "Account creation is disabled. Use the admin ID and password to sign in.")

@app.post("/api/auth/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(func.lower(User.email)==payload.email.lower()).first()
    if not user or user.role!="admin" or not verify_password(payload.password,user.password_hash): raise HTTPException(401,"Incorrect admin ID or password")
    return {"access_token":create_token(user),"token_type":"bearer","user":user_out(user)}

@app.get("/api/auth/me")
def me(user: User = Depends(get_current_user)): return user_out(user)

@app.get("/api/hackathons")
def list_hackathons(
    response: Response,
    q: str | None = None,
    category: str | None = None,
    mode: str | None = None,
    sort_by: str = "date_asc",
    limit: int | None = Query(default=None, ge=1, le=100),
    include_registration_count: bool = True,
    db: Session = Depends(get_db),
):
    if not include_registration_count and not q:
        response.headers["Cache-Control"] = PUBLIC_EVENT_CACHE
    registration_count = select(func.count(HackathonInterest.id)).where(HackathonInterest.hackathon_id==Hackathon.id).scalar_subquery().label("registration_count")
    query = db.query(Hackathon, public_poster_url_expression().label("poster_url")).options(load_only(Hackathon.id,Hackathon.title,Hackathon.description,Hackathon.category,Hackathon.organiser_name,Hackathon.event_date,Hackathon.deadline,Hackathon.mode)).filter(Hackathon.status=="approved")
    if include_registration_count:
        query = query.add_columns(registration_count)
    if q: query=query.filter(Hackathon.title.ilike(f"%{q}%"))
    if category and category!="All": query=query.filter(Hackathon.category==category)
    if mode and mode!="All": query=query.filter(Hackathon.mode==mode)
    if sort_by=="name_asc":
        query=query.order_by(func.lower(Hackathon.title).asc())
    elif sort_by=="name_desc":
        query=query.order_by(func.lower(Hackathon.title).desc())
    elif sort_by=="date_asc":
        query=query.order_by(case((Hackathon.event_date.is_(None),1),(Hackathon.event_date=="",1),else_=0),Hackathon.event_date.asc(),Hackathon.created_at.desc())
    elif sort_by=="date_desc":
        query=query.order_by(case((Hackathon.event_date.is_(None),1),(Hackathon.event_date=="",1),else_=0),Hackathon.event_date.desc(),Hackathon.created_at.desc())
    elif sort_by=="registrations_desc":
        query=query.order_by(registration_count.desc(),func.lower(Hackathon.title).asc())
    elif sort_by=="registrations_asc":
        query=query.order_by(registration_count.asc(),func.lower(Hackathon.title).asc())
    else:
        raise HTTPException(400,"Invalid sorting option")
    if limit is not None:
        query = query.limit(limit)
    if include_registration_count:
        return [{**hack_card_out(h, poster_url), "registration_count": count} for h, poster_url, count in query.all()]
    return [hack_card_out(h, poster_url) for h, poster_url in query.all()]

@app.post("/api/hackathons/{hackathon_id}/interest")
def create_interest(
    hackathon_id: int,
    payload: InterestIn,
    response: Response,
    continue_to_registration: bool = False,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    response.headers["Cache-Control"] = "private, no-store"
    registration_url = approved_registration_url(db, hackathon_id)
    if not payload.consent: raise HTTPException(400,"Consent is required to continue")
    student_unique_id=payload.student_unique_id.strip().upper()
    lock_hackathon_student_id(db, hackathon_id, student_unique_id)
    existing = db.query(HackathonInterest.id).filter(
        HackathonInterest.hackathon_id == hackathon_id,
        func.upper(HackathonInterest.student_unique_id) == student_unique_id,
    )
    if existing.first():
        db.rollback()
        raise HTTPException(409,"This college student ID is already registered for this hackathon")
    token=secrets.token_urlsafe(32)
    interest=HackathonInterest(unique_id=str(uuid.uuid4()),access_token_hash=hashlib.sha256(token.encode()).hexdigest(),hackathon_id=hackathon_id,student_name=payload.student_name.strip(),email=str(payload.email).lower(),phone=payload.phone.strip(),student_unique_id=student_unique_id,department=payload.department.strip(),year=payload.year.strip())
    db.add(interest)
    receipt = {"student_unique_id": student_unique_id, "access_token": token}
    if continue_to_registration:
        record_registration_click(db, hackathon_id, user)
        receipt["url"] = registration_url
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if existing.first():
            raise HTTPException(409,"This college student ID is already registered for this hackathon")
        raise
    return receipt

@app.get("/api/hackathons/{hackathon_id}")
def get_hackathon(hackathon_id: int, response: Response, db: Session = Depends(get_db)):
    row=db.query(Hackathon,public_poster_url_expression().label("poster_url")).options(load_only(Hackathon.id,Hackathon.title,Hackathon.description,Hackathon.category,Hackathon.organiser_name,Hackathon.event_date,Hackathon.deadline,Hackathon.mode,Hackathon.venue,Hackathon.eligibility,Hackathon.team_size,Hackathon.prize,Hackathon.registration_url,Hackathon.status,Hackathon.owner_id)).filter(Hackathon.id==hackathon_id,Hackathon.status=="approved").first()
    if not row: raise HTTPException(404,"Hackathon not found")
    h,poster_url=row
    response.headers["Cache-Control"] = PUBLIC_EVENT_CACHE
    data=hack_out(h,db,include_poster=False)
    data["poster_url"] = poster_url
    data.pop("registration_url",None)
    return data

@app.get("/api/hackathons/{hackathon_id}/poster")
def get_hackathon_poster(hackathon_id: int, db: Session = Depends(get_db)):
    poster_url=db.query(Hackathon.poster_url).filter(Hackathon.id==hackathon_id,Hackathon.status=="approved").scalar()
    if not poster_url or not poster_url.startswith("data:image/"):
        raise HTTPException(404,"Hackathon poster not found")
    header, separator, encoded = poster_url.partition(",")
    if not separator:
        raise HTTPException(404,"Hackathon poster not found")
    import base64, binascii
    try:
        image=base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(404,"Hackathon poster not found")
    media_type=header[5:].split(";",1)[0].lower()
    return Response(image, media_type=media_type, headers={"Cache-Control":"public, max-age=3600, s-maxage=3600", "X-Content-Type-Options":"nosniff"})

@app.post("/api/hackathons/{hackathon_id}/track/{event_type}")
def track(hackathon_id: int, event_type: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if event_type not in ("view","click"): raise HTTPException(400,"Invalid event")
    h=db.get(Hackathon,hackathon_id)
    if not h or h.status!="approved": raise HTTPException(404,"Hackathon not found")
    # Student-level analytics are recorded only when the student opted in.
    db.add(Engagement(hackathon_id=h.id,user_id=user.id if user.analytics_consent else None,event_type=event_type)); db.commit()
    return {"ok":True,"message":"Engagement recorded"}

def approved_registration_url(db, hackathon_id):
    url = db.query(Hackathon.registration_url).filter_by(id=hackathon_id, status="approved").scalar()
    if not url:
        raise HTTPException(404, "Hackathon not found")
    return url


def record_registration_click(db, hackathon_id, user):
    user_id = user.id if user and user.analytics_consent else None
    db.add(Engagement(hackathon_id=hackathon_id, user_id=user_id, event_type="click"))


@app.get("/api/hackathons/{hackathon_id}/go")
def go_to_registration(hackathon_id: int, response: Response, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user), interest_token: str | None = Header(default=None, alias="X-Interest-Token")):
    response.headers["Cache-Control"] = "private, no-store"
    url = approved_registration_url(db, hackathon_id)
    verify_interest_access(hackathon_id, interest_token, db)
    record_registration_click(db, hackathon_id, user)
    db.commit()
    return {"url": url}

@app.post("/api/organiser/hackathons")
def create_hackathon(payload: HackathonIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    data=payload.model_dump(); data["registration_url"]=str(payload.registration_url)
    h=Hackathon(**data,owner_id=user.id,status="approved")
    db.add(h); db.commit(); db.refresh(h); return hack_out(h,db)

@app.get("/api/organiser/hackathons")
def my_hackathons(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return [hack_out(h,db,True) for h in db.query(Hackathon).order_by(Hackathon.created_at.desc()).all()]

@app.put("/api/organiser/hackathons/{hid}")
def update_hackathon(hid: int, payload: HackathonIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h: raise HTTPException(404,"Hackathon not found")
    for k,v in payload.model_dump().items(): setattr(h,k,str(v) if k=="registration_url" else v)
    h.status="approved"; db.commit(); db.refresh(h); return hack_out(h,db)

@app.delete("/api/organiser/hackathons/{hid}")
def delete_hackathon(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h: raise HTTPException(404,"Hackathon not found")
    db.delete(h); db.commit(); return {"ok":True}

@app.get("/api/organiser/hackathons/{hid}/analytics")
def analytics(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h: raise HTTPException(404,"Hackathon not found")
    totals=dict(db.query(Engagement.event_type,func.count(Engagement.id)).filter(Engagement.hackathon_id==hid).group_by(Engagement.event_type).all())
    opted_in=(db.query(User.department,func.count(func.distinct(Engagement.user_id))).join(Engagement,Engagement.user_id==User.id).filter(Engagement.hackathon_id==hid,Engagement.user_id.isnot(None)).group_by(User.department).all())
    return {"views":totals.get("view",0),"link_clicks":totals.get("click",0),"identified_interest_by_department":[{"department":d or "Not provided","students":n} for d,n in opted_in]}

@app.get("/api/admin/pending")
def pending(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return [hack_out(h,db) for h in db.query(Hackathon).filter(Hackathon.status=="pending").all()]

@app.get("/api/admin/interests")
def admin_interests(
    response: Response,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    hackathon_title: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("admin")),
):
    response.headers["Cache-Control"] = "private, no-store"
    query = db.query(
        HackathonInterest.unique_id.label("submission_id"),
        HackathonInterest.student_unique_id,
        HackathonInterest.student_name,
        HackathonInterest.email,
        HackathonInterest.phone,
        HackathonInterest.department,
        HackathonInterest.year,
        HackathonInterest.hackathon_id,
        Hackathon.title.label("hackathon_title"),
        HackathonInterest.created_at,
    ).join(HackathonInterest.hackathon)
    if hackathon_title:
        query = query.filter(Hackathon.title == hackathon_title)
    query = query.order_by(HackathonInterest.created_at.desc(), HackathonInterest.id.desc()).offset(offset)
    if limit is None:
        return [dict(row._mapping) for row in query]
    rows = query.limit(limit + 1).all()
    titles = db.query(Hackathon.title).filter(Hackathon.interests.any()).distinct().order_by(Hackathon.title)
    return {
        "items": [dict(row._mapping) for row in rows[:limit]],
        "has_more": len(rows) > limit,
        "hackathon_names": [title for title, in titles],
    }

@app.delete("/api/admin/interests/{submission_id}")
def delete_admin_interest(submission_id: str, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    interest=db.query(HackathonInterest).filter_by(unique_id=submission_id).first()
    if not interest: raise HTTPException(404,"Student interest entry not found")
    db.delete(interest); db.commit()
    return {"ok":True,"message":"Student interest entry deleted"}

@app.get("/api/admin/admins")
def list_admins(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    admins=db.query(User).filter(User.role=="admin").order_by(func.lower(User.name)).all()
    return [{"id":admin.id,"name":admin.name,"email":admin.email} for admin in admins]

@app.post("/api/admin/admins")
def create_admin(payload: AdminCreateIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    email=str(payload.email).lower()
    if db.query(User).filter(func.lower(User.email)==email).first():
        raise HTTPException(409,"An account with this email already exists")
    admin=User(name=payload.name.strip(),email=email,password_hash=hash_password(payload.password),role="admin")
    db.add(admin); db.commit(); db.refresh(admin)
    return {"id":admin.id,"name":admin.name,"email":admin.email}

@app.put("/api/admin/admins/{admin_id}/password")
def update_admin_password(admin_id: int, payload: AdminPasswordUpdateIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    if admin_id!=user.id: raise HTTPException(403,"Admins can only change their own password")
    user.password_hash=hash_password(payload.password)
    db.commit()
    return {"ok":True,"message":"Your password has been updated"}

@app.post("/api/admin/admins/me/delete")
def delete_own_admin_account(payload: AdminDeleteIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    if not verify_password(payload.password,user.password_hash): raise HTTPException(401,"Account password is incorrect")
    replacement=db.query(User).filter(User.role=="admin",User.id!=user.id).order_by(User.id).first()
    if not replacement: raise HTTPException(409,"The last admin account cannot be deleted")
    db.query(Hackathon).filter(Hackathon.owner_id==user.id).update({Hackathon.owner_id:replacement.id},synchronize_session=False)
    db.query(Engagement).filter(Engagement.user_id==user.id).update({Engagement.user_id:None},synchronize_session=False)
    db.delete(user); db.commit()
    return {"ok":True,"message":"Your admin account has been deleted"}

@app.post("/api/admin/hackathons/{hid}/approve")
def approve(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h: raise HTTPException(404,"Hackathon not found")
    h.status="approved"; db.commit(); return {"ok":True}

@app.post("/api/admin/hackathons/{hid}/reject")
def reject(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h: raise HTTPException(404,"Hackathon not found")
    h.status="rejected"; db.commit(); return {"ok":True}

@app.post("/api/admin/seed-admin")
def seed_admin(secret: str, db: Session = Depends(get_db)):
    expected=os.getenv("ADMIN_SETUP_SECRET")
    if not expected or secret!=expected: raise HTTPException(403,"Invalid setup secret")
    email=os.getenv("ADMIN_EMAIL","admin@college.edu").lower(); password=os.getenv("ADMIN_PASSWORD")
    if not password or len(password)<12: raise HTTPException(400,"Set ADMIN_PASSWORD to at least 12 characters")
    if db.query(User).filter(User.email==email).first(): return {"ok":True,"message":"Admin already exists"}
    u=User(name="Platform Admin",email=email,password_hash=hash_password(password),role="admin")
    db.add(u); db.commit(); return {"ok":True,"message":"Admin created"}


