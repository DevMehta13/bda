"""10 Indian cities with 3 delivery zones each."""

CITIES = {
    "delhi": {
        "name": "Delhi NCR",
        "center": [28.6139, 77.2090],
        "zoom": 11,
        "zones": [
            {"name": "A", "label": "Central Delhi", "center_lat": 28.6139, "center_lng": 77.2090, "radius_km": 5.0},
            {"name": "B", "label": "Noida", "center_lat": 28.5355, "center_lng": 77.3910, "radius_km": 6.0},
            {"name": "C", "label": "Gurgaon", "center_lat": 28.4595, "center_lng": 77.0266, "radius_km": 5.5},
        ],
    },
    "mumbai": {
        "name": "Mumbai",
        "center": [19.0760, 72.8777],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "South Mumbai", "center_lat": 18.9388, "center_lng": 72.8354, "radius_km": 4.0},
            {"name": "B", "label": "Andheri-Bandra", "center_lat": 19.0596, "center_lng": 72.8295, "radius_km": 5.0},
            {"name": "C", "label": "Thane", "center_lat": 19.2183, "center_lng": 72.9781, "radius_km": 5.5},
        ],
    },
    "bangalore": {
        "name": "Bangalore",
        "center": [12.9716, 77.5946],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "MG Road / Indiranagar", "center_lat": 12.9716, "center_lng": 77.6200, "radius_km": 4.5},
            {"name": "B", "label": "Whitefield", "center_lat": 12.9698, "center_lng": 77.7500, "radius_km": 5.0},
            {"name": "C", "label": "Jayanagar / JP Nagar", "center_lat": 12.9250, "center_lng": 77.5830, "radius_km": 4.0},
        ],
    },
    "hyderabad": {
        "name": "Hyderabad",
        "center": [17.3850, 78.4867],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "HITEC City", "center_lat": 17.4435, "center_lng": 78.3772, "radius_km": 5.0},
            {"name": "B", "label": "Secunderabad", "center_lat": 17.4399, "center_lng": 78.4983, "radius_km": 4.5},
            {"name": "C", "label": "Old City / Charminar", "center_lat": 17.3616, "center_lng": 78.4747, "radius_km": 4.0},
        ],
    },
    "chennai": {
        "name": "Chennai",
        "center": [13.0827, 80.2707],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "T. Nagar / Mylapore", "center_lat": 13.0418, "center_lng": 80.2341, "radius_km": 4.0},
            {"name": "B", "label": "Anna Nagar", "center_lat": 13.0850, "center_lng": 80.2101, "radius_km": 4.5},
            {"name": "C", "label": "OMR / Sholinganallur", "center_lat": 12.9010, "center_lng": 80.2279, "radius_km": 5.0},
        ],
    },
    "kolkata": {
        "name": "Kolkata",
        "center": [22.5726, 88.3639],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "Park Street / Esplanade", "center_lat": 22.5520, "center_lng": 88.3529, "radius_km": 3.5},
            {"name": "B", "label": "Salt Lake", "center_lat": 22.5800, "center_lng": 88.4200, "radius_km": 4.5},
            {"name": "C", "label": "Howrah", "center_lat": 22.5958, "center_lng": 88.2636, "radius_km": 4.0},
        ],
    },
    "pune": {
        "name": "Pune",
        "center": [18.5204, 73.8567],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "Koregaon Park", "center_lat": 18.5362, "center_lng": 73.8930, "radius_km": 4.0},
            {"name": "B", "label": "Hinjewadi", "center_lat": 18.5912, "center_lng": 73.7390, "radius_km": 5.0},
            {"name": "C", "label": "Kothrud / Karve Nagar", "center_lat": 18.5074, "center_lng": 73.8077, "radius_km": 4.0},
        ],
    },
    "ahmedabad": {
        "name": "Ahmedabad",
        "center": [23.0225, 72.5714],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "SG Highway", "center_lat": 23.0300, "center_lng": 72.5100, "radius_km": 5.0},
            {"name": "B", "label": "Maninagar", "center_lat": 23.0000, "center_lng": 72.6100, "radius_km": 4.0},
            {"name": "C", "label": "Navrangpura", "center_lat": 23.0370, "center_lng": 72.5600, "radius_km": 3.5},
        ],
    },
    "jaipur": {
        "name": "Jaipur",
        "center": [26.9124, 75.7873],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "Malviya Nagar", "center_lat": 26.8500, "center_lng": 75.8100, "radius_km": 4.5},
            {"name": "B", "label": "Vaishali Nagar", "center_lat": 26.9120, "center_lng": 75.7390, "radius_km": 4.0},
            {"name": "C", "label": "Mansarovar", "center_lat": 26.8663, "center_lng": 75.7560, "radius_km": 4.0},
        ],
    },
    "lucknow": {
        "name": "Lucknow",
        "center": [26.8467, 80.9462],
        "zoom": 12,
        "zones": [
            {"name": "A", "label": "Hazratganj", "center_lat": 26.8498, "center_lng": 80.9459, "radius_km": 4.0},
            {"name": "B", "label": "Gomti Nagar", "center_lat": 26.8563, "center_lng": 81.0048, "radius_km": 5.0},
            {"name": "C", "label": "Aliganj", "center_lat": 26.8950, "center_lng": 80.9300, "radius_km": 3.5},
        ],
    },
}

DRIVER_NAMES = [
    "Rajesh Kumar", "Amit Sharma", "Vikram Singh", "Suresh Yadav", "Manoj Verma",
    "Deepak Gupta", "Rahul Joshi", "Arun Patel", "Sanjay Tiwari", "Karan Malhotra",
    "Nitin Chauhan", "Rohit Mehra", "Ajay Thakur", "Pankaj Dubey", "Vishal Nair",
]
