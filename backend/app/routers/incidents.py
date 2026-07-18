import datetime
from fastapi import APIRouter, HTTPException, status
from typing import Dict, Any, List
from app.models import IncidentCreate, IncidentResponse
from app.database import db_instance
from app.security import sanitize_html

router = APIRouter(prefix="/incidents", tags=["incidents"])

@router.post("/report", response_model=IncidentResponse)
async def report_incident(inc: IncidentCreate):
    # Sanitize inputs to prevent script/HTML injection
    sanitized_desc = sanitize_html(inc.description)
    sanitized_loc = sanitize_html(inc.location_name)
    
    new_id = f"inc_{int(datetime.datetime.utcnow().timestamp())}"
    incident_dict = {
        "_id": new_id,
        "description": sanitized_desc,
        "category": inc.category,
        "severity": inc.severity,
        "location_name": sanitized_loc,
        "lat": inc.lat,
        "lng": inc.lng,
        "status": "reported",
        "volunteer_assigned": None,
        "created_at": datetime.datetime.utcnow().isoformat()
    }
    
    saved = await db_instance.save_one("incidents", incident_dict)
    
    return IncidentResponse(
        id=saved["_id"],
        description=saved["description"],
        category=saved["category"],
        severity=saved["severity"],
        location_name=saved["location_name"],
        lat=saved["lat"],
        lng=saved["lng"],
        status=saved["status"],
        volunteer_assigned=saved["volunteer_assigned"],
        created_at=saved["created_at"]
    )

@router.get("/list", response_model=List[IncidentResponse])
async def list_incidents():
    data = await db_instance.get_collection_data("incidents")
    res = []
    for item in data:
        res.append(IncidentResponse(
            id=item["_id"],
            description=item["description"],
            category=item["category"],
            severity=item["severity"],
            location_name=item["location_name"],
            lat=item["lat"],
            lng=item["lng"],
            status=item["status"],
            volunteer_assigned=item.get("volunteer_assigned"),
            created_at=item["created_at"]
        ))
    # Sort by created_at descending
    res.sort(key=lambda x: x.created_at, reverse=True)
    return res

@router.post("/{incident_id}/dispatch")
async def dispatch_volunteer(incident_id: str, volunteer_name: str):
    query = {"_id": incident_id}
    update = {
        "$set": {
            "status": "dispatched",
            "volunteer_assigned": volunteer_name
        }
    }
    updated = await db_instance.update_one("incidents", query, update)
    if not updated:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"message": f"Successfully dispatched {volunteer_name} to incident {incident_id}."}

@router.post("/{incident_id}/resolve")
async def resolve_incident(incident_id: str):
    query = {"_id": incident_id}
    update = {
        "$set": {
            "status": "resolved"
        }
    }
    updated = await db_instance.update_one("incidents", query, update)
    if not updated:
        raise HTTPException(status_code=404, detail="Incident not found")
    return {"message": f"Successfully resolved incident {incident_id}."}
