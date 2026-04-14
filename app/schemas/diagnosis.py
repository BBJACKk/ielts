from pydantic import BaseModel, ConfigDict
from typing import List


class DiagnosisResponse(BaseModel):
    current_level_summary: str
    key_weaknesses: List[str]
    recommended_focus: List[str]

    model_config = ConfigDict(from_attributes=True)