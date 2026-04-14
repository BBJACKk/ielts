from pydantic import BaseModel


class WritingSubmit(BaseModel):
    user_id: int
    task_type: str   # task1 / task2
    prompt: str
    essay_text: str