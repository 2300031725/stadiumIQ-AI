from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=4)
    role: str = Field("Fan", description="Fan, Volunteer, Organizer, Security, Operations")
    preferred_language: str = Field("en", description="en, es, fr, ar, hi")
    accessibility_needed: bool = Field(False)

class UserLogin(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    username: str
    preferred_language: str
    accessibility_needed: bool

class IncidentCreate(BaseModel):
    description: str
    category: str = Field(..., description="medical, security, crowd, structure, other")
    severity: str = Field("medium", description="low, medium, high, critical")
    location_name: str
    lat: float
    lng: float

class IncidentResponse(BaseModel):
    id: str
    description: str
    category: str
    severity: str
    location_name: str
    lat: float
    lng: float
    status: str = "reported"  # reported, dispatched, resolved
    volunteer_assigned: Optional[str] = None
    created_at: str

class AIQuery(BaseModel):
    message: str
    role: str = "Fan"
    language: str = "en"
    lat: Optional[float] = None
    lng: Optional[float] = None
    accessibility: bool = False
    seat: Optional[str] = None
    stadium_state: Optional[str] = "pre_match"  # pre_match, live_match, exit

class RouteRequest(BaseModel):
    start_lat: float
    start_lng: float
    end_lat: float
    end_lng: float
    accessibility: bool = False
