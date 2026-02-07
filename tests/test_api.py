import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.spell_matcher import SpellMatcher
from src.inference import InferenceEngine

# Unit tests for logic changes (since we can't easily spin up uvicorn in a script without blocking)

def test_dynamic_spells():
    print("Testing Dynamic Spell Registration...")
    matcher = SpellMatcher()
    
    # Initially empty or default, let's clear to be sure
    matcher.clear_spells()
    assert matcher.match("fireball") is None
    
    # Register new spell
    new_spells = {"ice_shard": ["ice shard", "氷の矢"]}
    matcher.register_spells(new_spells)
    
    assert matcher.match("ice shard") == "ice_shard"
    assert matcher.match("fireball") is None
    print("Dynamic Spell Registration passed.")

def test_language_config():
    print("Testing Language Config...")
    engine = InferenceEngine()
    assert engine.language == "ja" # Default
    assert engine.task == "transcribe" # Default
    
    engine.set_language("en", "translate")
    assert engine.language == "en"
    assert engine.task == "translate"
    print("Language Config passed.")

if __name__ == "__main__":
    test_dynamic_spells()
    test_language_config()
