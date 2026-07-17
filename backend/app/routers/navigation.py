from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List
import math
from app.models import RouteRequest

router = APIRouter(prefix="/navigation", tags=["navigation"])

# Navigation Nodes definition
# Coordinates are designed to map smoothly on the stadium layout
NODES = {
    "gate_1": {"lat": 19.4350, "lng": -99.1332, "ada": True, "label": "Gate 1 (North)"},
    "gate_2": {"lat": 19.4326, "lng": -99.1300, "ada": True, "label": "Gate 2 (East)"},
    "gate_3": {"lat": 19.4300, "lng": -99.1332, "ada": True, "label": "Gate 3 (South)"},
    "gate_4": {"lat": 19.4326, "lng": -99.1360, "ada": True, "label": "Gate 4 (West)"},
    "gate_5": {"lat": 19.4340, "lng": -99.1310, "ada": True, "label": "Gate 5 (VIP/ADA)"},
    
    "north_inner": {"lat": 19.4338, "lng": -99.1332, "ada": True, "label": "North Corridor"},
    "south_inner": {"lat": 19.4314, "lng": -99.1332, "ada": True, "label": "South Corridor"},
    
    # East corridors - stairs vs elevator
    "east_stairs": {"lat": 19.4326, "lng": -99.1312, "ada": False, "label": "East Main Stairs"},
    "east_elevator": {"lat": 19.4326, "lng": -99.1316, "ada": True, "label": "East Elevators"},
    
    # West corridors - stairs vs elevator
    "west_stairs": {"lat": 19.4326, "lng": -99.1348, "ada": False, "label": "West Main Stairs"},
    "west_elevator": {"lat": 19.4326, "lng": -99.1345, "ada": True, "label": "West Elevators"},
    
    "stadium_center": {"lat": 19.4326, "lng": -99.1332, "ada": True, "label": "Pitch Center / Core"},
    
    # POIs mapping directly to nearest nodes
    "food_1": {"lat": 19.4335, "lng": -99.1320, "ada": True, "label": "Taco Goal"},
    "food_2": {"lat": 19.4315, "lng": -99.1315, "ada": True, "label": "FIFA Fan Feast"},
    "food_3": {"lat": 19.4318, "lng": -99.1345, "ada": True, "label": "Curry Corner"},
    "food_4": {"lat": 19.4325, "lng": -99.1348, "ada": True, "label": "Oasis Drinks"},
    
    "restroom_north": {"lat": 19.4338, "lng": -99.1338, "ada": True, "label": "Restroom North"},
    "restroom_south": {"lat": 19.4312, "lng": -99.1325, "ada": True, "label": "Restroom South"},
    "restroom_west": {"lat": 19.4328, "lng": -99.1350, "ada": True, "label": "Restroom West"},
    
    "medical_1": {"lat": 19.4330, "lng": -99.1325, "ada": True, "label": "Primary Medical Center"},
    "medical_2": {"lat": 19.4320, "lng": -99.1340, "ada": True, "label": "Field Aid Post 2"},
    
    "parking_a": {"lat": 19.4360, "lng": -99.1360, "ada": True, "label": "Parking Lot A"},
    "parking_b": {"lat": 19.4290, "lng": -99.1300, "ada": True, "label": "Parking Lot B"},
    
    "metro_hub": {"lat": 19.4380, "lng": -99.1332, "ada": True, "label": "Azteca Metro Station"},
    "bus_loop": {"lat": 19.4280, "lng": -99.1350, "ada": True, "label": "Bus Loop"},
    "rideshare_zone": {"lat": 19.4350, "lng": -99.1370, "ada": True, "label": "Rideshare Zone"},
    
    "refill_1": {"lat": 19.4332, "lng": -99.1318, "ada": True, "label": "Water Refill A"},
    "refill_2": {"lat": 19.4322, "lng": -99.1342, "ada": True, "label": "Water Refill B"}
}

# Graph Edges (Undirected map)
EDGES = [
    # External Gate to Transit connections
    ("gate_1", "metro_hub"),
    ("gate_4", "rideshare_zone"),
    ("gate_3", "bus_loop"),
    ("gate_1", "parking_a"),
    ("gate_2", "parking_b"),
    ("gate_5", "parking_b"),
    
    # Outer gates to corridors
    ("gate_1", "north_inner"),
    ("gate_5", "north_inner"),
    ("gate_3", "south_inner"),
    ("gate_2", "east_stairs"),
    ("gate_2", "east_elevator"),
    ("gate_4", "west_stairs"),
    ("gate_4", "west_elevator"),
    
    # Inner corridor to Core connections
    ("north_inner", "stadium_center"),
    ("south_inner", "stadium_center"),
    ("east_stairs", "stadium_center"),
    ("east_elevator", "stadium_center"),
    ("west_stairs", "stadium_center"),
    ("west_elevator", "stadium_center"),
    
    # POI to corridor/center links
    ("food_1", "north_inner"),
    ("food_2", "south_inner"),
    ("food_3", "west_elevator"),
    ("food_3", "west_stairs"),
    ("food_4", "west_elevator"),
    
    ("restroom_north", "north_inner"),
    ("restroom_south", "south_inner"),
    ("restroom_west", "west_elevator"),
    ("restroom_west", "west_stairs"),
    
    ("medical_1", "stadium_center"),
    ("medical_2", "stadium_center"),
    
    ("refill_1", "north_inner"),
    ("refill_2", "stadium_center")
]

def get_distance(node1_id: str, node2_id: str) -> float:
    n1 = NODES[node1_id]
    n2 = NODES[node2_id]
    # Simple Haversine approximation for short distance meters
    R = 6371000 # Earth radius meters
    lat1, lng1 = math.radians(n1["lat"]), math.radians(n1["lng"])
    lat2, lng2 = math.radians(n2["lat"]), math.radians(n2["lng"])
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def find_nearest_node(lat: float, lng: float, ada_only: bool) -> str:
    nearest_id = None
    min_dist = float('inf')
    
    # Define a temporary virtual node to measure distances
    n_temp = {"lat": lat, "lng": lng}
    for node_id, node_data in NODES.items():
        if ada_only and not node_data["ada"]:
            continue
            
        R = 6371000
        lat1, lng1 = math.radians(lat), math.radians(lng)
        lat2, lng2 = math.radians(node_data["lat"]), math.radians(node_data["lng"])
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlng/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        dist = R * c
        
        if dist < min_dist:
            min_dist = dist
            nearest_id = node_id
            
    return nearest_id

def dijkstra(start: str, target: str, ada_only: bool):
    """Computes the shortest route filtering by accessibility needs."""
    # Build adjacency list
    adj = {node: [] for node in NODES}
    for u, v in EDGES:
        # Check ADA compatibility
        if ada_only and (not NODES[u]["ada"] or not NODES[v]["ada"]):
            continue
        dist = get_distance(u, v)
        adj[u].append((v, dist))
        adj[v].append((u, dist))
        
    # Standard Dijkstra
    distances = {node: float('inf') for node in NODES}
    previous = {node: None for node in NODES}
    distances[start] = 0
    nodes_pool = list(NODES.keys())
    
    while nodes_pool:
        # Find minimum distance node
        current = min(nodes_pool, key=lambda n: distances[n])
        nodes_pool.remove(current)
        
        if distances[current] == float('inf'):
            break
            
        if current == target:
            break
            
        for neighbor, weight in adj[current]:
            alt = distances[current] + weight
            if alt < distances[neighbor]:
                distances[neighbor] = alt
                previous[neighbor] = current
                
    # Rebuild path
    path = []
    curr = target
    while curr:
        path.append(curr)
        curr = previous[curr]
    path.reverse()
    
    if path[0] == start:
        return path, distances[target]
    return [], float('inf')

@router.post("/route")
def get_route(req: RouteRequest):
    ada_only = req.accessibility
    
    # 1. Find nearest graph nodes to requested lat/lngs
    start_node = find_nearest_node(req.start_lat, req.start_lng, ada_only)
    end_node = find_nearest_node(req.end_lat, req.end_lng, ada_only)
    
    if not start_node or not end_node:
        raise HTTPException(status_code=400, detail="Cannot resolve nearest map points.")
        
    # 2. Dijkstra
    node_path, total_dist = dijkstra(start_node, end_node, ada_only)
    
    if not node_path:
        # Fallback to direct coordinates if graph is disconnected due to ADA filters
        node_path = [start_node, end_node]
        total_dist = get_distance(start_node, end_node)
        
    # 3. Build detailed steps and collect coordinates
    coordinates = []
    
    # Insert initial user input location if far from start node
    coordinates.append([req.start_lat, req.start_lng])
    
    steps = []
    acc_features = []
    
    for idx, node_id in enumerate(node_path):
        node = NODES[node_id]
        coordinates.append([node["lat"], node["lng"]])
        
        # Directions generation
        label = node["label"]
        if idx == 0:
            steps.append(f"Start near {label}.")
        else:
            prev_label = NODES[node_path[idx-1]]["label"]
            if "Elevator" in label:
                steps.append(f"Walk from {prev_label} to {label} and take it to the target level.")
                acc_features.append("Elevator Access")
            elif "Ramp" in label or "ADA" in label:
                steps.append(f"Proceed along the wheelchair-accessible ramp towards {label}.")
                acc_features.append("Accessible Ramp")
            elif "Stairs" in label:
                steps.append(f"Go up the stairs towards {label}.")
            else:
                steps.append(f"Head towards {label}.")
                
    # Insert destination coordinate
    coordinates.append([req.end_lat, req.end_lng])
    steps.append("You have arrived at your destination.")
    
    return {
        "route_coordinates": coordinates,
        "distance_meters": int(total_dist),
        "estimated_mins": max(1, int(total_dist / 80)),  # ~80m per min walk
        "steps": steps,
        "accessibility_route": ada_only,
        "accessibility_features": list(set(acc_features))
    }
