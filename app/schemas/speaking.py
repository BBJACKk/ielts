from pydantic import BaseModel,ConfigDict
from typing import Optional


class SpeakingResponse(BaseModel):
    id: int
    user_id: int
    prompt: Optional[str] = None
    audio_path: str
    transcript: Optional[str] = None
    estimated_band: Optional[str] = None
    ai_feedback: Optional[str] = None
    status: str

    model_config = ConfigDict(from_attributes=True)