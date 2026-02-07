import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.spell_matcher import SpellMatcher
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)

def test_phonetic_matching():
    matcher = SpellMatcher()
    
    # Register spells (English and Japanese)
    spells = {
        "fireball": ["fireball", "ファイアボール", "火の玉"],
        "heal": ["heal", "ヒール", "回復"],
    }
    matcher.register_spells(spells)
    
    # Test cases
    test_cases = [
        ("fireball", "fireball"),      # Exact English
        ("ファイアボール", "fireball"), # Exact Katakana
        ("火の玉", "fireball"),         # Exact Kanji
        ("ひのたま", "fireball"),       # Hiragana (should match "火の玉" phonetically)
        ("ヒノタマ", "fireball"),       # Katakana (should match "火の玉" phonetically)
        ("faia booru", "fireball"),    # English-ish? (Maybe not supported by pykakasi directly but let's see)
        ("fayer ball", "fireball"),    # Typo English
        ("カイフク", "heal"),           # Phonetic match for "回復"
        ("かいふく", "heal")            # Phonetic match for "回復"
    ]
    
    print("\n--- Testing Phonetic Matching ---")
    for text, expected in test_cases:
        result = matcher.match(text)
        status = "PASS" if result == expected else f"FAIL (Expected {expected}, got {result})"
        print(f"Input: '{text}' -> Match: {result} [{status}]")

if __name__ == "__main__":
    test_phonetic_matching()
