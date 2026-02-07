from pydantic import BaseModel
from typing import List, Optional

class SpellDefinition(BaseModel):
    id: str
    variations: List[str]

class SpellList(BaseModel):
    spells: List[SpellDefinition]

class LanguageConfig(BaseModel):
    language: str # "ja", "en", etc.
    task: str = "transcribe" # "transcribe" or "translate"
