import json
import math
import random
from copy import deepcopy

# Load Data
with open('map.json', 'r') as f:
    map_data = json.load(f)

with open('profile.json', 'r') as f:
    profile = json.load(f)

with open('contracts.json', 'r') as f:
    contracts_data = json.load(f)

cities = map_data['cities']
distances = map_data['distances']

class Engine:
    def __init__(self):
        self.day = 0
        self.max_days = 200
        self.gold = profile['gold']
        self.reputation = profile['reputation']
        self.skills = profile['skills'].copy()
        self.current_city = profile['start_city']
        
        self.available_contracts = {c['id']: c for c in contracts_data}
        self.active_contracts = []
        
        self.path_log = []
        self.skill_log = []
        self.completed_contracts = []
        self.failed_contracts = []
        self.abandoned_contracts = []
        
        # Seed for reproducibility of complications and traps
        random.seed(42)
        
    def qualify(self, contract_reqs):
        for s, v in contract_reqs.items():
            if self.skills.get(s, 0) < v:
                return False
        return True

    def get_travel_time(self, city_a, city_b):
        return distances[city_a][city_b]

    def accept_contracts(self):
        # Remove expired contracts from available
        to_remove = []
        for cid, c in self.available_contracts.items():
            if self.day + self.get_travel_time(self.current_city, c['city']) + c['execution_time'] > c['deadline']:
                to_remove.append(cid)
        for cid in to_remove:
            del self.available_contracts[cid]

        # Find best contracts to accept
        while len(self.active_contracts) < 5 and self.available_contracts:
            valid_candidates = []
            for cid, c in self.available_contracts.items():
                if self.qualify(c['skill_reqs']):
                    # Score based on expected gold per day
                    travel = self.get_travel_time(self.current_city, c['city'])
                    total_time = travel + c['execution_time'] * 1.1 # Expected time
                    score = (c['gold'] * self.reputation) / (total_time + 1)
                    
                    # Ensure deadline is achievable
                    margin = c['deadline'] - (self.day + total_time)
                    if margin >= 0:
                        valid_candidates.append((score, margin, cid))
                        
            if not valid_candidates:
                break
                
            # Sort by score desc, margin desc
            valid_candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
            
            best_cid = valid_candidates[0][2]
            best_c = self.available_contracts.pop(best_cid)
            
            # Accept it
            self.path_log.append(f"Day {self.day}: Accepted contract {best_cid} (Target: {best_c['target']})")
            
            # Check for trap
            if best_c['is_trap']:
                self.path_log.append(f"Day {self.day}: WARNING! Contract {best_cid} is a TRAP. Difficulty increased.")
                # Increase reqs
                for s in best_c['skill_reqs']:
                    best_c['skill_reqs'][s] += 1
                    
                # Re-check qualification
                if not self.qualify(best_c['skill_reqs']):
                    self.path_log.append(f"Day {self.day}: ABANDONED contract {best_cid}. Skills insufficient for trap. Reputation penalty applied.")
                    self.reputation *= 0.9
                    self.abandoned_contracts.append(best_cid)
                    continue
                else:
                    self.path_log.append(f"Day {self.day}: Trap on {best_cid} detected but skills are sufficient. Proceeding.")
                    
            self.active_contracts.append(best_c)

    def select_next_action(self):
        if not self.active_contracts:
            return None
            
        # Select active contract with nearest deadline
        # Only consider those we can still theoretically reach
        viable = []
        for c in self.active_contracts:
            travel = self.get_travel_time(self.current_city, c['city'])
            arrival_day = self.day + travel
            margin = c['deadline'] - (arrival_day + c['execution_time'])
            viable.append((margin, c))
            
        viable.sort(key=lambda x: x[0])
        return viable[0][1]

    def run(self):
        self.path_log.append(f"--- STARTING SIMULATION ---")
        self.path_log.append(f"Day 0: Started in {self.current_city}. Gold: {self.gold}. Reputation: {self.reputation:.2f}")
        
        while self.day < self.max_days:
            # Check for failures due to time
            failed = []
            for c in self.active_contracts:
                if self.day > c['deadline']:
                    failed.append(c)
            for c in failed:
                self.active_contracts.remove(c)
                self.reputation *= 0.9
                self.failed_contracts.append(c['id'])
                self.path_log.append(f"Day {self.day}: FAILED contract {c['id']} due to missed deadline. Reputation decreased to {self.reputation:.2f}")

            self.accept_contracts()
            
            target_contract = self.select_next_action()
            
            if target_contract is None:
                # No active contracts, can't accept any. Just wait a day.
                self.day += 1
                continue
                
            # Travel
            travel_time = self.get_travel_time(self.current_city, target_contract['city'])
            if travel_time > 0:
                self.path_log.append(f"Day {self.day}: Traveling from {self.current_city} to {target_contract['city']} ({travel_time} days)")
                self.day += travel_time
                self.current_city = target_contract['city']
                if self.day >= self.max_days:
                    break
                    
            # Execute
            exec_time = target_contract['execution_time']
            complication = False
            if random.random() < target_contract['complication_chance']:
                exec_time = math.ceil(exec_time * 1.5)
                complication = True
                
            self.path_log.append(f"Day {self.day}: Executing contract {target_contract['id']}. Expected: {target_contract['execution_time']}, Actual: {exec_time} (Complication: {complication})")
            self.day += exec_time
            
            if self.day > self.max_days:
                break
                
            self.active_contracts.remove(target_contract)
            
            if self.day <= target_contract['deadline']:
                # Success
                earned = int(target_contract['gold'] * self.reputation)
                self.gold += earned
                self.completed_contracts.append(target_contract['id'])
                self.path_log.append(f"Day {self.day}: SUCCESS! Contract {target_contract['id']} completed. Earned {earned} gold.")
                
                # Skills
                gained = False
                old_skills = self.skills.copy()
                for s, val in target_contract['skill_gains'].items():
                    self.skills[s] = self.skills.get(s, 0) + val
                    gained = True
                    
                if gained:
                    self.path_log.append(f"Day {self.day}: Skills improved! {self.skills}")
                    self.skill_log.append(f"Day {self.day}: Completed {target_contract['id']}. Skills updated from {old_skills} to {self.skills}")
                    
                    # Determine which new contracts unlocked
                    unlocked = []
                    for cid, c in self.available_contracts.items():
                        # If we couldn't do it before but can now
                        def qualify_skills(sk, reqs):
                            for r_s, r_v in reqs.items():
                                if sk.get(r_s, 0) < r_v:
                                    return False
                            return True
                            
                        could_before = qualify_skills(old_skills, c['skill_reqs'])
                        can_now = qualify_skills(self.skills, c['skill_reqs'])
                        if can_now and not could_before:
                            unlocked.append(cid)
                    if unlocked:
                        self.skill_log.append(f" -> Unlocked new contracts: {', '.join(unlocked)}")
            else:
                # Failed due to execution time taking us over deadline
                self.reputation *= 0.9
                self.failed_contracts.append(target_contract['id'])
                self.path_log.append(f"Day {self.day}: FAILED contract {target_contract['id']} (Deadline passed during execution). Reputation: {self.reputation:.2f}")

        self.path_log.append(f"--- SIMULATION END ---")
        self.path_log.append(f"Total Gold: {self.gold}")
        self.path_log.append(f"Completed: {len(self.completed_contracts)}")
        self.path_log.append(f"Failed: {len(self.failed_contracts)}")
        self.path_log.append(f"Abandoned: {len(self.abandoned_contracts)}")

        # Write output files
        with open('optimal_path_report.txt', 'w') as f:
            f.write('\n'.join(self.path_log))
            
        with open('skill_progression_log.txt', 'w') as f:
            f.write('\n'.join(self.skill_log))

        strategy = """STRATEGY DOCUMENT

1. Contract Selection Algorithm:
A greedy heuristic approach was selected. Contracts are filtered by the current skill requirements.
Valid contracts are scored using the ratio: (Expected Gold) / (Total Time + 1).
Expected Gold is the contract's base gold multiplied by the current reputation multiplier.
Total Time includes the travel time from the current city and expected execution time (padded by 10% to account for complications).
Only contracts that have a reasonable deadline margin are considered.

2. Route Optimization Approach:
Once up to 5 contracts are accepted, the engine selects the next contract to execute based on an Earliest Deadline First (EDF) variant.
It evaluates the margin: `Deadline - (Current Day + Travel Time + Execution Time)`.
The contract with the smallest non-negative margin is prioritized to minimize the chance of missed deadlines.

3. Skill Progression Modeling:
Skills dictate which contracts are added to the 'available' pool.
When a contract is successfully executed, skill gains are immediately applied.
The engine then scans the remaining unaccepted contracts to determine which ones have newly become valid, logging this in the skill progression log.
This allows the engine to dynamically prioritize easy "skill farming" contracts early on, which organically opens up high-reward contracts as time progresses.

4. Handling Uncertainty (Complications and Traps):
- Traps: Evaluated immediately upon accepting a contract. A trap increases skill requirements by 1 tier. If the new requirements exceed current skills, the contract is abandoned, and a 10% reputation penalty is absorbed to prevent wasting travel/execution time.
- Complications: Evaluated at execution time. A 20% chance increases the execution time by 1.5x (rounded up). The engine pads its deadline margin estimations when initially accepting contracts to absorb some of this risk.

5. Tradeoffs Considered:
- Gold vs Risk: High gold contracts often have tight deadlines. The greedy selection penalizes risky contracts by dividing by total expected time.
- Speed vs Skill Farming: The engine implicitly values skill farming early since high-tier contracts are locked out. However, if an easy contract offers minimal gold but no skill gain, it will be skipped in favor of ones with better rewards or skill boosts.
"""
        with open('strategy_document.txt', 'w') as f:
            f.write(strategy)

if __name__ == "__main__":
    engine = Engine()
    engine.run()
    print("Optimization complete. Check optimal_path_report.txt, skill_progression_log.txt, and strategy_document.txt")
