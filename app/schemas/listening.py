from pydantic import BaseModel
from typing import List


class ListeningSubmit(BaseModel):
    user_id: int
    user_answers: List[str]
    answer_key: List[str]