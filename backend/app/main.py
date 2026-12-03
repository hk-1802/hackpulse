import os, hashlib, secrets, uuid
from dotenv import load_dotenv
load_dotenv()
from fastapi import FastAPI, Depends, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, EmailStr, Field, HttpUrl
from sqlalchemy.orm import Session
from sqlalchemy import func, case
from .database import Base, engine, get_db, SessionLocal
from .models import User, Hackathon, Engagement, HackathonInterest
from .security import hash_password, verify_password, create_token, get_current_user, get_optional_user, require_roles

Base.metadata.create_all(bind=engine)
app = FastAPI(title="HackPulse API", version="1.0.0", description="College hackathon discovery and broadcasting platform")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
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
    phone: str = Field(min_length=7, max_length=40)
    consent: bool
class LoginIn(BaseModel):
    email: EmailStr
    password: str
class HackathonIn(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str
    category: str = "General"
    poster_url: str | None = None
    organiser_name: str
    event_date: str | None = None
    deadline: str | None = None
    mode: str = "Offline"
    venue: str | None = None
    eligibility: str | None = None
    team_size: str | None = None
    prize: str | None = None
    registration_url: HttpUrl


def user_out(u):
    return {"id":u.id,"name":u.name,"email":u.email,"role":u.role,"department":u.department,"year":u.year,"organisation":u.organisation,"analytics_consent":u.analytics_consent}
def hack_out(h, db, include_stats=False):
    data = {"id":h.id,"title":h.title,"description":h.description,"category":h.category,"poster_url":h.poster_url,"organiser_name":h.organiser_name,"event_date":h.event_date,"deadline":h.deadline,"mode":h.mode,"venue":h.venue,"eligibility":h.eligibility,"team_size":h.team_size,"prize":h.prize,"registration_url":h.registration_url,"status":h.status,"owner_id":h.owner_id}
    if include_stats:
        rows = db.query(Engagement.event_type, func.count(Engagement.id)).filter(Engagement.hackathon_id==h.id).group_by(Engagement.event_type).all()
        stats = dict(rows); data["views"] = stats.get("view",0); data["link_clicks"] = stats.get("click",0)
    return data

def hack_card_out(h):
    return {"id":h.id,"title":h.title,"description":(h.description or "")[:120],"category":h.category,"poster_url":h.poster_url,"organiser_name":h.organiser_name,"event_date":h.event_date,"deadline":h.deadline,"mode":h.mode}

def verify_interest_access(hackathon_id, token, db):
    if not token:
        raise HTTPException(403, "Submit the student details form to view this hackathon")
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    interest = db.query(HackathonInterest).filter_by(hackathon_id=hackathon_id, access_token_hash=token_hash).first()
    if not interest:
        raise HTTPException(403, "Student details are required to view this hackathon")
    return interest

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
def list_hackathons(q: str | None = None, category: str | None = None, mode: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Hackathon).filter(Hackathon.status=="approved")
    if q: query=query.filter(Hackathon.title.ilike(f"%{q}%"))
    if category and category!="All": query=query.filter(Hackathon.category==category)
    if mode and mode!="All": query=query.filter(Hackathon.mode==mode)
    return [hack_card_out(h) for h in query.order_by(Hackathon.created_at.desc()).all()]

@app.post("/api/hackathons/{hackathon_id}/interest")
def create_interest(hackathon_id: int, payload: InterestIn, db: Session = Depends(get_db)):
    h=db.get(Hackathon,hackathon_id)
    if not h or h.status!="approved": raise HTTPException(404,"Hackathon not found")
    if not payload.consent: raise HTTPException(400,"Consent is required to continue")
    token=secrets.token_urlsafe(32)
    interest=HackathonInterest(unique_id=str(uuid.uuid4()),access_token_hash=hashlib.sha256(token.encode()).hexdigest(),hackathon_id=h.id,student_name=payload.student_name.strip(),email=str(payload.email).lower(),phone=payload.phone.strip())
    db.add(interest); db.commit(); db.refresh(interest)
    return {"unique_id":interest.unique_id,"access_token":token}

@app.get("/api/hackathons/{hackathon_id}")
def get_hackathon(hackathon_id: int, db: Session = Depends(get_db), interest_token: str | None = Header(default=None, alias="X-Interest-Token")):
    h=db.get(Hackathon,hackathon_id)
    if not h or h.status!="approved": raise HTTPException(404,"Hackathon not found")
    verify_interest_access(h.id, interest_token, db)
    return hack_out(h,db)

@app.post("/api/hackathons/{hackathon_id}/track/{event_type}")
def track(hackathon_id: int, event_type: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if event_type not in ("view","click"): raise HTTPException(400,"Invalid event")
    h=db.get(Hackathon,hackathon_id)
    if not h or h.status!="approved": raise HTTPException(404,"Hackathon not found")
    # Student-level analytics are recorded only when the student opted in.
    db.add(Engagement(hackathon_id=h.id,user_id=user.id if user.analytics_consent else None,event_type=event_type)); db.commit()
    return {"ok":True,"message":"Engagement recorded"}

@app.get("/api/hackathons/{hackathon_id}/go")
def go_to_registration(hackathon_id: int, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user), interest_token: str | None = Header(default=None, alias="X-Interest-Token")):
    h=db.get(Hackathon,hackathon_id)
    if not h or h.status!="approved": raise HTTPException(404,"Hackathon not found")
    verify_interest_access(h.id, interest_token, db)
    # Anonymous clicks are not associated with an identity. Logged-in opted-in students can use track first.
    db.add(Engagement(hackathon_id=h.id,user_id=user.id if user and user.analytics_consent else None,event_type="click")); db.commit()
    return {"url":h.registration_url}

@app.post("/api/organiser/hackathons")
def create_hackathon(payload: HackathonIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    data=payload.model_dump(); data["registration_url"]=str(payload.registration_url)
    h=Hackathon(**data,owner_id=user.id,status="approved")
    db.add(h); db.commit(); db.refresh(h); return hack_out(h,db)

@app.get("/api/organiser/hackathons")
def my_hackathons(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return [hack_out(h,db,True) for h in db.query(Hackathon).filter(Hackathon.owner_id==user.id).order_by(Hackathon.created_at.desc()).all()]

@app.put("/api/organiser/hackathons/{hid}")
def update_hackathon(hid: int, payload: HackathonIn, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h or h.owner_id!=user.id: raise HTTPException(404,"Hackathon not found")
    for k,v in payload.model_dump().items(): setattr(h,k,str(v) if k=="registration_url" else v)
    h.status="approved"; db.commit(); db.refresh(h); return hack_out(h,db)

@app.delete("/api/organiser/hackathons/{hid}")
def delete_hackathon(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h or h.owner_id!=user.id: raise HTTPException(404,"Hackathon not found")
    db.delete(h); db.commit(); return {"ok":True}

@app.get("/api/organiser/hackathons/{hid}/analytics")
def analytics(hid: int, db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    h=db.get(Hackathon,hid)
    if not h or h.owner_id!=user.id: raise HTTPException(404,"Hackathon not found")
    totals=dict(db.query(Engagement.event_type,func.count(Engagement.id)).filter(Engagement.hackathon_id==hid).group_by(Engagement.event_type).all())
    opted_in=(db.query(User.department,func.count(func.distinct(Engagement.user_id))).join(Engagement,Engagement.user_id==User.id).filter(Engagement.hackathon_id==hid,Engagement.user_id.isnot(None)).group_by(User.department).all())
    return {"views":totals.get("view",0),"link_clicks":totals.get("click",0),"identified_interest_by_department":[{"department":d or "Not provided","students":n} for d,n in opted_in]}

@app.get("/api/admin/pending")
def pending(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    return [hack_out(h,db) for h in db.query(Hackathon).filter(Hackathon.status=="pending").all()]

@app.get("/api/admin/interests")
def admin_interests(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    rows=db.query(HackathonInterest).order_by(HackathonInterest.created_at.desc()).all()
    return [{"unique_id":i.unique_id,"student_name":i.student_name,"email":i.email,"phone":i.phone,"hackathon_id":i.hackathon_id,"hackathon_title":i.hackathon.title,"created_at":i.created_at.isoformat() if i.created_at else None} for i in rows]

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


