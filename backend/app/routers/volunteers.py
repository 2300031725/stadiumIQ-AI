from fastapi import APIRouter
from typing import Dict, Any, List
from app.database import db_instance
from app.routers.stadium import get_stadium_status

router = APIRouter(prefix="/volunteers", tags=["volunteers"])

MOCK_VOLUNTEERS = [
    {"id": "vol_1", "name": "Carlos Gomez", "role": "Crowd Control", "location": "Gate 1", "status": "active"},
    {"id": "vol_2", "name": "Amira Al-Farsi", "role": "Multilingual Guide", "location": "Gate 5", "status": "active"},
    {"id": "vol_3", "name": "Deepak Patel", "role": "Medical Assistant", "location": "Medical Center 1", "status": "on_break"},
    {"id": "vol_4", "name": "Marie Dupont", "role": "Accessibility Aide", "location": "Restroom West", "status": "active"},
    {"id": "vol_5", "name": "John Smith", "role": "General Info", "location": "Taco Goal", "status": "active"},
    {"id": "vol_6", "name": "Lucia Fernandez", "role": "Crowd Control", "location": "Gate 3", "status": "active"}
]

@router.get("/list")
async def get_volunteers():
    return MOCK_VOLUNTEERS

@router.get("/recommendations")
async def get_deployment_recommendations(stadium_state: str = "pre_match"):
    """
    Analyzes current stadium congestion and active incident list to recommend volunteer deployments.
    """
    # 1. Fetch live metrics
    status = get_stadium_status(stadium_state)
    gates = status.get("gates", [])
    food = status.get("food_courts", [])
    
    # 2. Fetch incidents
    incidents = await db_instance.get_collection_data("incidents", {"status": "reported"})
    
    recommendations = []
    
    # Check Gate congestion
    for gate in gates:
        if gate["congestion"] > 80:
            recommendations.append({
                "id": f"rec_gate_{gate['id']}",
                "target_location": gate["name"],
                "volunteers_needed": 3,
                "priority": "HIGH",
                "reason": f"Gate congestion is extremely high ({gate['congestion']}%). Direct queue management is required."
            })
        elif gate["congestion"] > 60:
            recommendations.append({
                "id": f"rec_gate_{gate['id']}",
                "target_location": gate["name"],
                "volunteers_needed": 1,
                "priority": "MEDIUM",
                "reason": f"Moderate gate traffic ({gate['congestion']}%). Station volunteer for directions."
            })

    # Check Food Court congestion
    for f in food:
        if f["congestion"] > 80:
            recommendations.append({
                "id": f"rec_food_{f['id']}",
                "target_location": f["name"],
                "volunteers_needed": 2,
                "priority": "MEDIUM",
                "reason": f"High crowd concentration around food outlets. Restructure crowd flows."
            })

    # Dispatch to Incidents
    for inc in incidents:
        priority = "CRITICAL" if inc["severity"] in ["high", "critical"] else "HIGH"
        role_type = "Medical volunteer" if inc["category"] == "medical" else "Security volunteer"
        recommendations.append({
            "id": f"rec_inc_{inc['_id']}",
            "target_location": inc["location_name"],
            "volunteers_needed": 2,
            "priority": priority,
            "reason": f"Active {inc['category']} incident reported ({inc['description'][:30]}...). Dispatch {role_type} immediately."
        })
        
    # Default recommendations if everything is calm
    if not recommendations:
        recommendations.append({
            "id": "rec_default",
            "target_location": "Gate 5 (VIP/ADA)",
            "volunteers_needed": 1,
            "priority": "LOW",
            "reason": "Ensure accessibility assistance is stationed at designated gates."
        })
        
    # Sort recommendations by priority (CRITICAL -> HIGH -> MEDIUM -> LOW)
    priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    recommendations.sort(key=lambda r: priority_order.get(r["priority"], 4))
    
    return {
        "stadium_state": stadium_state,
        "recommendations": recommendations
    }
