import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.spell_matcher import SpellMatcher
import logging

# Configure logging to stdout
logging.basicConfig(level=logging.INFO)

def debug_failure():
    matcher = SpellMatcher()
    
    # Register spell
    spells = {
        "fireball": ["fireball", "ファイアボール", "火の玉"]
    }
    matcher.register_spells(spells)
    
    # The failing input from user log
    input_text = "Fireball!"
    
    print(f"\nTesting input: '{input_text}'")
    match = matcher.match(input_text)
    print(f"Match Result: {match}")

    # Also test with other punctuation
    input_text_2 = "I said fire robot, nothing appears on t"
    print(f"\nTesting input: '{input_text_2}'")
    match_2 = matcher.match(input_text_2)
    print(f"Match Result: {match_2}")

if __name__ == "__main__":
    debug_failure()
