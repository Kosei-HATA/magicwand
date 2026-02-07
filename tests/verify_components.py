import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config import Config
from src.spell_matcher import SpellMatcher
import logging

logging.basicConfig(level=logging.INFO)

def test_config():
    logging.info("Testing Config...")
    logging.info(f"System: {Config.SYSTEM}")
    logging.info(f"Device: {Config.DEVICE}")
    logging.info(f"Compute Type: {Config.COMPUTE_TYPE}")
    assert Config.SAMPLE_RATE == 16000
    logging.info("Config test passed.")

def test_spell_matcher():
    logging.info("Testing SpellMatcher...")
    matcher = SpellMatcher()
    
    # Exact match
    assert matcher.match("fireball") == "fireball"
    
    # Fuzzy match
    assert matcher.match("fireboll") == "fireball"  # Levenshtein distance check
    
    # Japanese match
    assert matcher.match("ファイアボール") == "fireball"
    
    # Partial match
    assert matcher.match("I cast a fireball now") == "fireball"
    
    logging.info("SpellMatcher test passed.")

if __name__ == "__main__":
    test_config()
    test_spell_matcher()
