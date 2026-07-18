from fastapi import APIRouter
from typing import Dict, Any, List
import random

router = APIRouter(prefix="/stadium", tags=["stadium"])

# Static Layout Coordinates (Aztec Stadium Area, CDMX)
STADIUM_CENTER = [19.4326, -99.1332]

STADIUM_METRICS = {
    "gates": [
        {"id": "gate_1", "name": "Gate 1 (North Entry)", "lat": 19.4350, "lng": -99.1332, "accessibility": True},
        {"id": "gate_2", "name": "Gate 2 (East Entry)", "lat": 19.4326, "lng": -99.1300, "accessibility": False},
        {"id": "gate_3", "name": "Gate 3 (South Entry)", "lat": 19.4300, "lng": -99.1332, "accessibility": True},
        {"id": "gate_4", "name": "Gate 4 (West Entry)", "lat": 19.4326, "lng": -99.1360, "accessibility": False},
        {"id": "gate_5", "name": "Gate 5 (VIP & Accessibility)", "lat": 19.4340, "lng": -99.1310, "accessibility": True}
    ],
    "food_courts": [
        {"id": "food_1", "name": "Taco Goal (Mexican)", "lat": 19.4335, "lng": -99.1320, "vegetarian": True, "eco_friendly": True},
        {"id": "food_2", "name": "FIFA Fan Feast (Burgers)", "lat": 19.4315, "lng": -99.1315, "vegetarian": False, "eco_friendly": False},
        {"id": "food_3", "name": "Curry Corner (Indian Veg)", "lat": 19.4318, "lng": -99.1345, "vegetarian": True, "eco_friendly": True},
        {"id": "food_4", "name": "Oasis Drinks", "lat": 19.4325, "lng": -99.1348, "vegetarian": True, "eco_friendly": True}
    ],
    "restrooms": [
        {"id": "restroom_north", "name": "Restroom North", "lat": 19.4338, "lng": -99.1338, "accessibility": True},
        {"id": "restroom_south", "name": "Restroom South", "lat": 19.4312, "lng": -99.1325, "accessibility": False},
        {"id": "restroom_west", "name": "Restroom West (ADA Compliant)", "lat": 19.4328, "lng": -99.1350, "accessibility": True}
    ],
    "parking": [
        {"id": "parking_a", "name": "Parking Lot A (General)", "lat": 19.4360, "lng": -99.1360, "total_slots": 800, "accessibility": False},
        {"id": "parking_b", "name": "Parking Lot B (ADA & VIP)", "lat": 19.4290, "lng": -99.1300, "total_slots": 300, "accessibility": True}
    ],
    "eco_stations": [
        {"id": "refill_1", "name": "Water Refill Station A", "lat": 19.4332, "lng": -99.1318},
        {"id": "refill_2", "name": "Water Refill Station B", "lat": 19.4322, "lng": -99.1342},
        {"id": "recycle_1", "name": "Recycling Hub North", "lat": 19.4334, "lng": -99.1328},
        {"id": "recycle_2", "name": "Recycling Hub South", "lat": 19.4314, "lng": -99.1335}
    ],
    "medical_centers": [
        {"id": "medical_1", "name": "Primary Medical Center", "lat": 19.4330, "lng": -99.1325},
        {"id": "medical_2", "name": "Field Aid Post 2", "lat": 19.4320, "lng": -99.1340}
    ],
    "transit": [
        {"id": "metro_hub", "name": "Azteca Metro Station", "lat": 19.4380, "lng": -99.1332, "type": "metro"},
        {"id": "bus_loop", "name": "Stadium Shuttle Bus Loop", "lat": 19.4280, "lng": -99.1350, "type": "bus"},
        {"id": "rideshare_zone", "name": "Uber/Didi Rideshare Zone", "lat": 19.4350, "lng": -99.1370, "type": "rideshare"}
    ]
}

# Simple cache dictionary for metrics simulation optimization
_stadium_status_cache = {}

@router.get("/status")
def get_stadium_status(state: str = "pre_match", bypass_cache: bool = False):
    """
    Returns simulated live congestion levels based on match timing.
    Uses in-memory caching to optimize server load and network efficiency.
    """
    if not bypass_cache and state in _stadium_status_cache:
        return _stadium_status_cache[state]
        
    response_data = {}
    
    # Use a localized Random instance to avoid global state side-effects (e.g. breaking test runner seeds)
    seed_offset = len(state)
    local_random = random.Random(seed_offset)
    
    # 1. Gates
    gates_list = []
    for g in STADIUM_METRICS["gates"]:
        g_copy = dict(g)
        if state == "pre_match":
            # Gate 1 & 3 are very busy
            congestion = 85 if g["id"] in ["gate_1", "gate_3"] else 60
        elif state == "live_match":
            congestion = 15 if g["id"] != "gate_5" else 10
        else: # exit
            congestion = 95 if g["id"] in ["gate_1", "gate_2", "gate_4"] else 40
        
        # Add random variability using local generator
        congestion = min(100, max(5, congestion + local_random.randint(-10, 10)))
        wait_time = int(congestion * 0.4)  # wait time in minutes
        g_copy.update({"congestion": congestion, "wait_time_mins": wait_time})
        gates_list.append(g_copy)
    response_data["gates"] = gates_list

    # 2. Food Courts
    food_list = []
    for f in STADIUM_METRICS["food_courts"]:
        f_copy = dict(f)
        if state == "pre_match":
            congestion = 45
        elif state == "live_match":
            congestion = 80 if f["id"] in ["food_1", "food_3"] else 60
        else: # exit
            congestion = 10
        
        congestion = min(100, max(5, congestion + local_random.randint(-15, 15)))
        wait_time = int(congestion * 0.25)
        f_copy.update({"congestion": congestion, "wait_time_mins": wait_time})
        food_list.append(f_copy)
    response_data["food_courts"] = food_list

    # 3. Restrooms
    restrooms_list = []
    for r in STADIUM_METRICS["restrooms"]:
        r_copy = dict(r)
        if state == "pre_match":
            congestion = 30
        elif state == "live_match":
            congestion = 85 if r["id"] == "restroom_north" else 75
        else: # exit
            congestion = 20
        
        congestion = min(100, max(5, congestion + local_random.randint(-10, 10)))
        wait_time = int(congestion * 0.15)
        r_copy.update({"congestion": congestion, "wait_time_mins": wait_time})
        restrooms_list.append(r_copy)
    response_data["restrooms"] = restrooms_list

    # 4. Parking
    parking_list = []
    for p in STADIUM_METRICS["parking"]:
        p_copy = dict(p)
        if state == "pre_match":
            occupancy = 92 if p["id"] == "parking_a" else 85
        elif state == "live_match":
            occupancy = 98 if p["id"] == "parking_a" else 89
        else: # exit
            occupancy = 40
        
        occupancy = min(100, max(0, occupancy + local_random.randint(-5, 5)))
        p_copy.update({"occupancy_percent": occupancy, "available_slots": int(p["total_slots"] * (1 - occupancy/100.0))})
        parking_list.append(p_copy)
    response_data["parking"] = parking_list

    # 5. Eco Stations, Medical, Transit
    response_data["eco_stations"] = STADIUM_METRICS["eco_stations"]
    response_data["medical_centers"] = STADIUM_METRICS["medical_centers"]
    
    transit_list = []
    for t in STADIUM_METRICS["transit"]:
        t_copy = dict(t)
        if state == "pre_match":
            congestion = 75
        elif state == "live_match":
            congestion = 25
        else: # exit
            congestion = 98 if t["type"] == "metro" else 85
        
        congestion = min(100, max(5, congestion + local_random.randint(-5, 10)))
        t_copy.update({"congestion": congestion, "frequency_mins": 3 if state == "exit" else 10})
        transit_list.append(t_copy)
    response_data["transit"] = transit_list

    # Overall Summary
    response_data["summary"] = {
        "stadium_state": state,
        "active_attendees": 82450 if state != "exit" else 35200,
        "carbon_saved_kg": 1845.2,
        "temperature_celsius": 24,
        "humidity_percent": 55,
        "match_info": "Mexico vs Italy (Group Stage)"
    }
    
    # Save calculated values to cache
    _stadium_status_cache[state] = response_data
    return response_data
