import Levenshtein
import logging
import pykakasi
import jellyfish
import json
import os

class SpellMatcher:
    def __init__(self, threshold=0.6):
        self.threshold = threshold
        self.spells = {} # {spell_id: [variations]}
        
        # Phonetic mapping: {phonetic_key: spell_id}
        # We store tuples of (key, spell_id, type)
        # Type: 'kana' or 'meta'
        self.phonetic_spells = []
        
        # Persistence
        import json
        import os
        self.filepath = "spells.json"
        
        # Initialize pykakasi
        self.kks = pykakasi.kakasi()
        
        # Load spells on init
        self.load_spells()

    def load_spells(self):
        """Load spells from JSON file."""
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Expected format: {"spell_id": ["var1", "var2"], ...}
                    if isinstance(data, dict):
                        self.register_spells(data, save=False)
                        logging.info(f"Loaded {len(data)} spells from {self.filepath}")
            except Exception as e:
                logging.error(f"Failed to load spells from {self.filepath}: {e}")
        else:
            logging.info("No spells.json found. Starting with empty/default spells.")

    def save_spells(self):
        """Save current spells to JSON file."""
        try:
            with open(self.filepath, 'w', encoding='utf-8') as f:
                json.dump(self.spells, f, indent=4, ensure_ascii=False)
            logging.info(f"Saved {len(self.spells)} spells to {self.filepath}")
        except Exception as e:
            logging.error(f"Failed to save spells to {self.filepath}: {e}")

    def _to_katakana(self, text: str) -> str:
        """Convert text to Katakana (Japanese Phonetic)"""
        if not text:
            return ""
        result = self.kks.convert(text)
        phonetic = "".join([item['kana'] for item in result])
        return phonetic.lower().strip()

    def _to_metaphone(self, text: str) -> str:
        """Convert text to Metaphone (English Phonetic)"""
        if not text:
            return ""
        # jellyfish.metaphone returns a string representation of the phonetic code
        return jellyfish.metaphone(text)

    def register_spells(self, spells: dict, save: bool = True):
        """
        Register a dictionary of spells {id: [variations]}
        """
        self.spells.update(spells)
        
        # Rebuild phonetic map
        self.phonetic_spells = []
        for spell_id, variations in self.spells.items():
            for v in variations:
                # 1. Katakana version (Best for Japanese)
                k = self._to_katakana(v)
                self.phonetic_spells.append((k, spell_id, 'kana'))
                
                # 2. Metaphone version (Best for English)
                m = self._to_metaphone(v)
                if m: # Metaphone might be empty for some symbols
                    self.phonetic_spells.append((m, spell_id, 'meta'))
                
                # 3. Original version (normalized) fallback
                norm_v = v.lower().strip()
                self.phonetic_spells.append((norm_v, spell_id, 'orig'))
                    
        logging.info(f"Registered {len(spells)} spells with phonetic variations.")
        
        if save:
            self.save_spells()

    def clear_spells(self):
        self.spells = {}
        self.phonetic_spells = []
        logging.info("Cleared all spells.")

    def match(self, text: str):
        """
        Find best matching spell using hybrid comparison.
        """
        if not self.phonetic_spells:
            return None

        # Prepare inputs
        input_kana = self._to_katakana(text)
        input_meta = self._to_metaphone(text)
        input_orig = text.lower().strip()
        
        best_match = None
        best_score = 0.0
        match_details = ""
        
        for p_var, spell_id, p_type in self.phonetic_spells:
            score = 0.0
            
            # Compare based on type
            if p_type == 'kana':
                # Similar Katakana?
                if p_var and input_kana:
                    if p_var in input_kana: # Strong inclusion
                        score = 1.0
                    else:
                        score = Levenshtein.ratio(input_kana, p_var)
            
            elif p_type == 'meta':
                # Similar Metaphone?
                if p_var and input_meta:
                     # Metaphone distance is integer (0 = match)
                     # We need to convert to 0.0-1.0 score
                     # Max len is rough upper bound
                     dist = Levenshtein.distance(input_meta, p_var)
                     max_len = max(len(input_meta), len(p_var))
                     if max_len == 0:
                         score = 1.0 if dist == 0 else 0.0
                     else:
                         score = 1.0 - (dist / max_len)
            
            elif p_type == 'orig':
                # Standard Levenshtein on text
                if p_var in input_orig:
                    score = 0.95
                else:
                    score = Levenshtein.ratio(input_orig, p_var)

            if score > best_score:
                best_score = score
                best_match = spell_id
                match_details = f"{p_type}: {p_var} vs Input"

        if best_score >= self.threshold:
            logging.info(f"Spell matched: {best_match} (score: {best_score:.2f}) via {match_details}")
            return best_match
        
        return None
