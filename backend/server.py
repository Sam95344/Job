from fastapi import FastAPI, APIRouter, HTTPException, Depends, UploadFile, File, Form, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import random
import asyncio
import resend
from twilio.rest import Client as TwilioClient

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# Resend Email
resend.api_key = os.environ.get("RESEND_API_KEY", "")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "onboarding@resend.dev")

# Twilio SMS
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_VERIFY_SERVICE = os.environ.get("TWILIO_VERIFY_SERVICE", "")
twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_ACCOUNT_SID else None

# Security
security = HTTPBearer()

# Create the main app
app = FastAPI(title="TECHNOTECH NOVA SOLUTIONS API")
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ============== MODELS ==============

class UserRole(str):
    ADMIN = "admin"
    RECRUITER = "recruiter"
    CANDIDATE = "candidate"

class JobType(str):
    FULL_TIME = "full-time"
    PART_TIME = "part-time"
    INTERNSHIP = "internship"
    CONTRACT = "contract"

class ApplicationStatus(str):
    PENDING = "pending"
    SHORTLISTED = "shortlisted"
    REJECTED = "rejected"
    ACCEPTED = "accepted"

# User Models
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: str
    mobile: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    mobile: Optional[str] = None
    email_verified: bool = False
    mobile_verified: bool = False
    profile_completed: bool = False
    created_at: str

class Token(BaseModel):
    access_token: str
    token_type: str
    user: User

# Profile Models
class Education(BaseModel):
    level: str  # 10th, 12th, diploma, graduation, pg
    institution: str
    board_university: str
    marks: str
    passing_year: str

class Experience(BaseModel):
    company: str
    job_title: str
    start_date: str
    end_date: Optional[str] = None
    responsibilities: str

class Project(BaseModel):
    title: str
    description: str
    link: Optional[str] = None

class CandidateProfile(BaseModel):
    id: str
    user_id: str
    gender: Optional[str] = None
    dob: Optional[str] = None
    address: Optional[str] = None
    education: List[Education] = []
    experience: List[Experience] = []
    skills: List[str] = []
    projects: List[Project] = []
    portfolio_links: List[str] = []
    resume_url: Optional[str] = None
    profile_image_url: Optional[str] = None

class CandidateProfileUpdate(BaseModel):
    gender: Optional[str] = None
    dob: Optional[str] = None
    address: Optional[str] = None
    education: Optional[List[Education]] = None
    experience: Optional[List[Experience]] = None
    skills: Optional[List[str]] = None
    projects: Optional[List[Project]] = None
    portfolio_links: Optional[List[str]] = None

# Company Models
class CompanyProfile(BaseModel):
    id: str
    user_id: str
    company_name: str
    website: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None

class CompanyProfileUpdate(BaseModel):
    company_name: Optional[str] = None
    website: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    description: Optional[str] = None

# Job Models
class JobCreate(BaseModel):
    title: str
    category: str
    job_type: str
    skills_required: List[str]
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    experience_required: Optional[str] = None
    openings: int
    location: str
    description: str
    last_date: str

class Job(BaseModel):
    id: str
    recruiter_id: str
    company_name: str
    title: str
    category: str
    job_type: str
    skills_required: List[str]
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    experience_required: Optional[str] = None
    openings: int
    location: str
    description: str
    last_date: str
    status: str = "pending"  # pending, approved, rejected
    created_at: str
    applicants_count: int = 0

# Application Models
class ApplicationCreate(BaseModel):
    job_id: str

class Application(BaseModel):
    id: str
    job_id: str
    candidate_id: str
    candidate_name: str
    candidate_email: str
    resume_url: Optional[str] = None
    status: str
    applied_at: str

class ApplicationStatusUpdate(BaseModel):
    status: str

# Message Models
class MessageCreate(BaseModel):
    receiver_id: str
    message: str

class Message(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    message: str
    timestamp: str
    read: bool = False

# OTP Models
class SendOTPRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None
    type: str  # email or mobile

class VerifyOTPRequest(BaseModel):
    email: Optional[EmailStr] = None
    mobile: Optional[str] = None
    otp: str
    type: str

# Stats Models
class AdminStats(BaseModel):
    total_users: int
    total_recruiters: int
    total_jobs: int
    total_applications: int
    pending_jobs: int

# ============== UTILITY FUNCTIONS ==============

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        user_doc = await db.users.find_one({"id": user_id}, {"_id": 0, "password": 0})
        if not user_doc:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user_doc
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid authentication")

async def get_admin_user(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin access required")
    return current_user

async def send_email_otp(email: str, otp: str):
    if not resend.api_key:
        logger.warning("Resend API key not configured. Skipping email.")
        return
    
    html_content = f"""
    <div style="font-family: Arial, sans-serif; padding: 20px;">
        <h2>TECHNOTECH NOVA SOLUTIONS - Email Verification</h2>
        <p>Your OTP for email verification is:</p>
        <h1 style="color: #4f46e5; font-size: 32px;">{otp}</h1>
        <p>This OTP will expire in 10 minutes.</p>
    </div>
    """
    
    params = {
        "from": SENDER_EMAIL,
        "to": [email],
        "subject": "Email Verification OTP - TECHNOTECH NOVA SOLUTIONS",
        "html": html_content
    }
    
    try:
        await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Email OTP sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send email: {str(e)}")

async def send_sms_otp(mobile: str):
    if not twilio_client or not TWILIO_VERIFY_SERVICE:
        logger.warning("Twilio not configured. Skipping SMS.")
        return
    
    try:
        verification = await asyncio.to_thread(
            lambda: twilio_client.verify.services(TWILIO_VERIFY_SERVICE)
            .verifications.create(to=mobile, channel="sms")
        )
        logger.info(f"SMS OTP sent to {mobile}")
        return verification.status
    except Exception as e:
        logger.error(f"Failed to send SMS: {str(e)}")
        raise

# ============== AUTH ENDPOINTS ==============

@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserRegister):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    hashed_password = get_password_hash(user_data.password)
    
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hashed_password,
        "full_name": user_data.full_name,
        "role": user_data.role,
        "mobile": user_data.mobile,
        "email_verified": False,
        "mobile_verified": False,
        "profile_completed": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user_doc)
    
    # Create profile based on role
    if user_data.role == UserRole.CANDIDATE:
        profile_doc = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "gender": None,
            "dob": None,
            "address": None,
            "education": [],
            "experience": [],
            "skills": [],
            "projects": [],
            "portfolio_links": [],
            "resume_url": None,
            "profile_image_url": None
        }
        await db.candidate_profiles.insert_one(profile_doc)
    elif user_data.role == UserRole.RECRUITER:
        profile_doc = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "company_name": "",
            "website": None,
            "industry": None,
            "company_size": None,
            "description": None,
            "logo_url": None
        }
        await db.company_profiles.insert_one(profile_doc)
    
    # Generate token
    access_token = create_access_token(data={"sub": user_id})
    
    user_dict = {k: v for k, v in user_doc.items() if k != "password"}
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_dict
    }

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user_doc = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    
    if not user_doc or not verify_password(credentials.password, user_doc["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user_doc["id"]})
    
    user_dict = {k: v for k, v in user_doc.items() if k != "password"}
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_dict
    }

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: dict = Depends(get_current_user)):
    return current_user

# ============== OTP ENDPOINTS ==============

@api_router.post("/otp/send")
async def send_otp(request: SendOTPRequest):
    otp = str(random.randint(100000, 999999))
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    otp_doc = {
        "id": str(uuid.uuid4()),
        "email": request.email,
        "mobile": request.mobile,
        "otp": otp,
        "type": request.type,
        "expires_at": expires_at.isoformat(),
        "used": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.otps.insert_one(otp_doc)
    
    if request.type == "email" and request.email:
        await send_email_otp(request.email, otp)
    elif request.type == "mobile" and request.mobile:
        await send_sms_otp(request.mobile)
    
    return {"status": "success", "message": "OTP sent successfully"}

@api_router.post("/otp/verify")
async def verify_otp(request: VerifyOTPRequest, current_user: dict = Depends(get_current_user)):
    query = {"type": request.type, "otp": request.otp, "used": False}
    
    if request.type == "email":
        query["email"] = request.email
    else:
        query["mobile"] = request.mobile
    
    otp_doc = await db.otps.find_one(query, {"_id": 0})
    
    if not otp_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    expires_at = datetime.fromisoformat(otp_doc["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="OTP expired")
    
    # Mark OTP as used
    await db.otps.update_one({"id": otp_doc["id"]}, {"$set": {"used": True}})
    
    # Update user verification status
    update_data = {}
    if request.type == "email":
        update_data["email_verified"] = True
    else:
        update_data["mobile_verified"] = True
    
    await db.users.update_one({"id": current_user["id"]}, {"$set": update_data})
    
    return {"status": "success", "message": "Verification successful"}

# ============== PROFILE ENDPOINTS ==============

@api_router.get("/profile/candidate")
async def get_candidate_profile(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    profile = await db.candidate_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return profile

@api_router.put("/profile/candidate")
async def update_candidate_profile(
    profile_data: CandidateProfileUpdate,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    update_data = {k: v for k, v in profile_data.dict(exclude_unset=True).items() if v is not None}
    
    if update_data:
        await db.candidate_profiles.update_one(
            {"user_id": current_user["id"]},
            {"$set": update_data}
        )
        
        # Check if profile is complete
        profile = await db.candidate_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
        is_complete = (
            profile.get("resume_url") and
            len(profile.get("education", [])) > 0 and
            len(profile.get("skills", [])) > 0
        )
        
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": {"profile_completed": is_complete}}
        )
    
    profile = await db.candidate_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    return profile

@api_router.post("/profile/candidate/resume")
async def upload_resume(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    # Mock resume upload - in production, use cloud storage
    resume_url = f"https://storage.example.com/resumes/{current_user['id']}/resume.pdf"
    
    await db.candidate_profiles.update_one(
        {"user_id": current_user["id"]},
        {"$set": {"resume_url": resume_url}}
    )
    
    return {"resume_url": resume_url}

@api_router.get("/profile/company")
async def get_company_profile(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    profile = await db.company_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    
    return profile

@api_router.put("/profile/company")
async def update_company_profile(
    profile_data: CompanyProfileUpdate,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    update_data = {k: v for k, v in profile_data.dict(exclude_unset=True).items() if v is not None}
    
    if update_data:
        await db.company_profiles.update_one(
            {"user_id": current_user["id"]},
            {"$set": update_data}
        )
        
        is_complete = bool(profile_data.company_name)
        await db.users.update_one(
            {"id": current_user["id"]},
            {"$set": {"profile_completed": is_complete}}
        )
    
    profile = await db.company_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    return profile

# ============== JOB ENDPOINTS ==============

@api_router.post("/jobs", response_model=Job)
async def create_job(job_data: JobCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    company = await db.company_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    
    job_id = str(uuid.uuid4())
    job_doc = {
        "id": job_id,
        "recruiter_id": current_user["id"],
        "company_name": company.get("company_name", "Unknown Company"),
        **job_data.dict(),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "applicants_count": 0
    }
    
    await db.jobs.insert_one(job_doc)
    
    return {k: v for k, v in job_doc.items() if k != "_id"}

@api_router.get("/jobs")
async def get_jobs(
    search: Optional[str] = None,
    job_type: Optional[str] = None,
    location: Optional[str] = None,
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    query = {"status": "approved"}
    
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"company_name": {"$regex": search, "$options": "i"}}
        ]
    
    if job_type:
        query["job_type"] = job_type
    
    if location:
        query["location"] = {"$regex": location, "$options": "i"}
    
    if category:
        query["category"] = category
    
    jobs = await db.jobs.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    total = await db.jobs.count_documents(query)
    
    return {"jobs": jobs, "total": total}

@api_router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return job

@api_router.get("/jobs/recruiter/my-jobs")
async def get_my_jobs(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    jobs = await db.jobs.find({"recruiter_id": current_user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"jobs": jobs}

@api_router.delete("/jobs/{job_id}")
async def delete_job(job_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job or job["recruiter_id"] != current_user["id"]:
        raise HTTPException(status_code=404, detail="Job not found")
    
    await db.jobs.delete_one({"id": job_id})
    return {"status": "success"}

# ============== APPLICATION ENDPOINTS ==============

@api_router.post("/applications", response_model=Application)
async def apply_job(app_data: ApplicationCreate, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    # Check if already applied
    existing = await db.applications.find_one({
        "job_id": app_data.job_id,
        "candidate_id": current_user["id"]
    }, {"_id": 0})
    
    if existing:
        raise HTTPException(status_code=400, detail="Already applied to this job")
    
    # Get candidate profile
    profile = await db.candidate_profiles.find_one({"user_id": current_user["id"]}, {"_id": 0})
    
    app_id = str(uuid.uuid4())
    app_doc = {
        "id": app_id,
        "job_id": app_data.job_id,
        "candidate_id": current_user["id"],
        "candidate_name": current_user["full_name"],
        "candidate_email": current_user["email"],
        "resume_url": profile.get("resume_url"),
        "status": ApplicationStatus.PENDING,
        "applied_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.applications.insert_one(app_doc)
    
    # Update job applicant count
    await db.jobs.update_one({"id": app_data.job_id}, {"$inc": {"applicants_count": 1}})
    
    return {k: v for k, v in app_doc.items() if k != "_id"}

@api_router.get("/applications/my-applications")
async def get_my_applications(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    applications = await db.applications.find(
        {"candidate_id": current_user["id"]},
        {"_id": 0}
    ).sort("applied_at", -1).to_list(100)
    
    # Get job details for each application
    for app in applications:
        job = await db.jobs.find_one({"id": app["job_id"]}, {"_id": 0})
        app["job"] = job
    
    return {"applications": applications}

@api_router.get("/applications/job/{job_id}")
async def get_job_applications(job_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    # Verify job belongs to recruiter
    job = await db.jobs.find_one({"id": job_id, "recruiter_id": current_user["id"]}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    applications = await db.applications.find({"job_id": job_id}, {"_id": 0}).sort("applied_at", -1).to_list(100)
    
    return {"applications": applications}

@api_router.put("/applications/{app_id}/status")
async def update_application_status(
    app_id: str,
    status_update: ApplicationStatusUpdate,
    current_user: dict = Depends(get_current_user)
):
    if current_user["role"] != UserRole.RECRUITER:
        raise HTTPException(status_code=403, detail="Recruiter access only")
    
    # Get application and verify
    app = await db.applications.find_one({"id": app_id}, {"_id": 0})
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    job = await db.jobs.find_one({"id": app["job_id"], "recruiter_id": current_user["id"]}, {"_id": 0})
    if not job:
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    await db.applications.update_one({"id": app_id}, {"$set": {"status": status_update.status}})
    
    return {"status": "success"}

@api_router.get("/applications/saved-jobs")
async def get_saved_jobs(current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    saved = await db.saved_jobs.find({"user_id": current_user["id"]}, {"_id": 0}).to_list(100)
    
    job_ids = [s["job_id"] for s in saved]
    jobs = await db.jobs.find({"id": {"$in": job_ids}}, {"_id": 0}).to_list(100)
    
    return {"jobs": jobs}

@api_router.post("/applications/save-job/{job_id}")
async def save_job(job_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    # Check if already saved
    existing = await db.saved_jobs.find_one({
        "user_id": current_user["id"],
        "job_id": job_id
    }, {"_id": 0})
    
    if existing:
        raise HTTPException(status_code=400, detail="Job already saved")
    
    saved_doc = {
        "id": str(uuid.uuid4()),
        "user_id": current_user["id"],
        "job_id": job_id,
        "saved_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.saved_jobs.insert_one(saved_doc)
    return {"status": "success"}

@api_router.delete("/applications/save-job/{job_id}")
async def unsave_job(job_id: str, current_user: dict = Depends(get_current_user)):
    if current_user["role"] != UserRole.CANDIDATE:
        raise HTTPException(status_code=403, detail="Candidate access only")
    
    await db.saved_jobs.delete_one({"user_id": current_user["id"], "job_id": job_id})
    return {"status": "success"}

# ============== MESSAGE ENDPOINTS ==============

@api_router.post("/messages")
async def send_message(msg_data: MessageCreate, current_user: dict = Depends(get_current_user)):
    msg_id = str(uuid.uuid4())
    msg_doc = {
        "id": msg_id,
        "sender_id": current_user["id"],
        "receiver_id": msg_data.receiver_id,
        "message": msg_data.message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "read": False
    }
    
    await db.messages.insert_one(msg_doc)
    return {k: v for k, v in msg_doc.items() if k != "_id"}

@api_router.get("/messages/conversations")
async def get_conversations(current_user: dict = Depends(get_current_user)):
    messages = await db.messages.find({
        "$or": [
            {"sender_id": current_user["id"]},
            {"receiver_id": current_user["id"]}
        ]
    }, {"_id": 0}).sort("timestamp", -1).to_list(1000)
    
    # Group by conversation partner
    conversations = {}
    for msg in messages:
        partner_id = msg["receiver_id"] if msg["sender_id"] == current_user["id"] else msg["sender_id"]
        
        if partner_id not in conversations:
            partner = await db.users.find_one({"id": partner_id}, {"_id": 0, "password": 0})
            conversations[partner_id] = {
                "partner": partner,
                "messages": []
            }
        
        conversations[partner_id]["messages"].append(msg)
    
    return {"conversations": list(conversations.values())}

@api_router.get("/messages/chat/{user_id}")
async def get_chat(user_id: str, current_user: dict = Depends(get_current_user)):
    messages = await db.messages.find({
        "$or": [
            {"sender_id": current_user["id"], "receiver_id": user_id},
            {"sender_id": user_id, "receiver_id": current_user["id"]}
        ]
    }, {"_id": 0}).sort("timestamp", 1).to_list(1000)
    
    # Mark messages as read
    await db.messages.update_many(
        {"sender_id": user_id, "receiver_id": current_user["id"], "read": False},
        {"$set": {"read": True}}
    )
    
    return {"messages": messages}

# ============== ADMIN ENDPOINTS ==============

@api_router.get("/admin/stats")
async def get_admin_stats(current_user: dict = Depends(get_admin_user)):
    total_users = await db.users.count_documents({"role": UserRole.CANDIDATE})
    total_recruiters = await db.users.count_documents({"role": UserRole.RECRUITER})
    total_jobs = await db.jobs.count_documents({})
    total_applications = await db.applications.count_documents({})
    pending_jobs = await db.jobs.count_documents({"status": "pending"})
    
    return {
        "total_users": total_users,
        "total_recruiters": total_recruiters,
        "total_jobs": total_jobs,
        "total_applications": total_applications,
        "pending_jobs": pending_jobs
    }

@api_router.get("/admin/users")
async def get_all_users(
    role: Optional[str] = None,
    current_user: dict = Depends(get_admin_user)
):
    query = {}
    if role:
        query["role"] = role
    
    users = await db.users.find(query, {"_id": 0, "password": 0}).sort("created_at", -1).to_list(1000)
    return {"users": users}

@api_router.get("/admin/jobs/pending")
async def get_pending_jobs(current_user: dict = Depends(get_admin_user)):
    jobs = await db.jobs.find({"status": "pending"}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return {"jobs": jobs}

@api_router.put("/admin/jobs/{job_id}/approve")
async def approve_job(job_id: str, current_user: dict = Depends(get_admin_user)):
    await db.jobs.update_one({"id": job_id}, {"$set": {"status": "approved"}})
    return {"status": "success"}

@api_router.put("/admin/jobs/{job_id}/reject")
async def reject_job(job_id: str, current_user: dict = Depends(get_admin_user)):
    await db.jobs.update_one({"id": job_id}, {"$set": {"status": "rejected"}})
    return {"status": "success"}

@api_router.delete("/admin/users/{user_id}")
async def delete_user(user_id: str, current_user: dict = Depends(get_admin_user)):
    await db.users.delete_one({"id": user_id})
    await db.candidate_profiles.delete_many({"user_id": user_id})
    await db.company_profiles.delete_many({"user_id": user_id})
    await db.applications.delete_many({"candidate_id": user_id})
    await db.jobs.delete_many({"recruiter_id": user_id})
    return {"status": "success"}

# ============== ROOT ==============

@api_router.get("/")
async def root():
    return {"message": "TECHNOTECH NOVA SOLUTIONS API", "version": "1.0"}

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
