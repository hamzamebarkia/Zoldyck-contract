import json
import random

# Cities
cities = [
    "Padokea", "Yorknew", "Meteor City", "NGL", "Gordeau",
    "Kakin", "Whale Island", "Heavens Arena", "Greed Island", "Zaban"
]

# Map (fully connected, random travel times 1 to 10 days)
map_data = {
    "cities": cities,
    "distances": {}
}

random.seed(42)

for i in range(len(cities)):
    map_data["distances"][cities[i]] = {}
    for j in range(len(cities)):
        if i == j:
            map_data["distances"][cities[i]][cities[j]] = 0
        elif j > i:
            dist = random.randint(1, 10)
            map_data["distances"][cities[i]][cities[j]] = dist
        else:
            map_data["distances"][cities[i]][cities[j]] = map_data["distances"][cities[j]][cities[i]]

with open("map.json", "w") as f:
    json.dump(map_data, f, indent=4)

# Starting Profile
profile = {
    "start_city": "Padokea",
    "gold": 0,
    "reputation": 1.0,
    "skills": {
        "stealth": 1,
        "combat": 1,
        "tracking": 1
    }
}

with open("profile.json", "w") as f:
    json.dump(profile, f, indent=4)

# Contracts
contracts = []
for i in range(50):
    city = random.choice(cities)
    gold = random.randint(50, 500)
    
    # Requirements
    req_stealth = random.randint(1, 5)
    req_combat = random.randint(1, 5)
    req_tracking = random.randint(1, 5)
    
    # Scale rewards by requirements
    gold += (req_stealth + req_combat + req_tracking) * 20
    
    deadline = random.randint(20, 180) # spread throughout the 200 days
    exec_time = random.randint(2, 7)
    
    # Skill gains (only 1 or 2 gains per contract)
    gains = {}
    for skill in ["stealth", "combat", "tracking"]:
        if random.random() < 0.3:
            gains[skill] = 1
            
    is_trap = random.random() < 0.2
    
    contracts.append({
        "id": f"C{i+1:02d}",
        "target": f"Target_{i+1}",
        "city": city,
        "gold": gold,
        "deadline": deadline,
        "execution_time": exec_time,
        "skill_reqs": {
            "stealth": req_stealth,
            "combat": req_combat,
            "tracking": req_tracking
        },
        "skill_gains": gains,
        "is_trap": is_trap,
        "complication_chance": 0.2
    })

with open("contracts.json", "w") as f:
    json.dump(contracts, f, indent=4)

print("Mock data generated: map.json, profile.json, contracts.json")
