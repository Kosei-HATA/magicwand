import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.spell_matcher import SpellMatcher
import pykakasi

def debug_english():
    matcher = SpellMatcher()
    
    # Register likely intended spells
    spells = {
        "protego": ["protego", "protection", "プロテコ"],
        "fireball": ["fireball", "ファイアボール"]
    }
    matcher.register_spells(spells)
    
    # Failed transcriptions from user log
    inputs = [
        "Protagon",
        "protago!",
        "for a taggle!",
        "Bye.", # Suspected fireball?
        "Thank you."
    ]
    
    print("\n--- English Phonetic Debug ---")
    kks = pykakasi.kakasi()
    
    for text in inputs:
        # Check what pykakasi does
        res = kks.convert(text)
        kana = "".join([item['kana'] for item in res])
        print(f"Original: '{text}' -> PyKakasi Kana: '{kana}'")
        
        # Check match
        match = matcher.match(text)
        print(f"Match Result: {match}\n")

    print("\n--- Jellyfish Metaphone Debug ---")
    import jellyfish
    
    for text in inputs:
        # Metaphone
        meta = jellyfish.metaphone(text)
        print(f"Original: '{text}' -> Metaphone: '{meta}'")
        
        # Compare with 'protego' metaphone
        target_meta = jellyfish.metaphone("protego")
        print(f"Target 'protego' ({target_meta}) vs Input ({meta}) -> Distance: {jellyfish.levenshtein_distance(target_meta, meta)}")
        
        # Compare with 'fireball' metaphone
        target_meta_fire = jellyfish.metaphone("fireball")
        print(f"Target 'fireball' ({target_meta_fire}) vs Input ({meta}) -> Distance: {jellyfish.levenshtein_distance(target_meta_fire, meta)}\n")

if __name__ == "__main__":
    debug_english()
