import sys
import os
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.spell_matcher import SpellMatcher
import logging

# Configure logging to stdout
logging.basicConfig(level=logging.INFO)

def test_persistence():
    filepath = "spells.json"
    
    # Clean up previous run
    if os.path.exists(filepath):
        os.remove(filepath)
    
    print("\n--- Phase 1: Initial Run (No File) ---")
    matcher = SpellMatcher()
    matcher.register_spells({"test_spell": ["abracadabra"]}, save=True)
    
    # Check if file exists
    if os.path.exists(filepath):
        print("Success: spells.json created.")
        with open(filepath) as f:
            print(f"Content: {f.read()}")
    else:
        print("Failure: spells.json NOT created.")
        
    print("\n--- Phase 2: Restart (Load File) ---")
    # New instance should load from file
    matcher2 = SpellMatcher()
    if "test_spell" in matcher2.spells:
        print("Success: test_spell loaded from file.")
    else:
        print("Failure: test_spell NOT loaded.")

    # Clean up
    if os.path.exists(filepath):
        os.remove(filepath)

if __name__ == "__main__":
    test_persistence()
