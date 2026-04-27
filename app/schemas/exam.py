from pydantic import BaseModel, ConfigDict
from typing import Literal


class ExamQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    book_no: int
    test_no: int
    module: str
    part_or_passage: str | None = None
    question_no: int
    question_type: str | None = None
    instruction: str | None = None
    question_text: str
    options: str | None = None
    answer: str | None = None
    has_answer: bool
    source_page: int | None = None
    source_file: str | None = None


class ExamQuestionList(BaseModel):
    total: int
    items: list[ExamQuestionOut]


class ExamSetSummary(BaseModel):
    book_no: int
    test_no: int
    module: str
    question_count: int
    answered_count: int


class ExamQuestionTypeSummary(BaseModel):
    module: str
    question_type: str | None
    question_count: int


class ExamQualitySummary(BaseModel):
    book_no: int
    total_count: int
    answered_count: int
    missing_answer_count: int
    needs_review_count: int


class ExamAudioTrack(BaseModel):
    book_no: int
    test_no: int
    part_no: int
    label: str
    url: str
    file_name: str


class ExamReadingPassageOut(BaseModel):
    book_no: int
    test_no: int
    passage_no: int
    title: str | None = None
    passage_text: str
    source_page: int | None = None
    source_file: str | None = None


class ExamQuestionAssetOut(BaseModel):
    book_no: int
    test_no: int
    module: str
    question_type: str | None = None
    question_start: int
    question_end: int
    source_page: int | None = None
    source_file: str | None = None
    file_name: str
    url: str


class ExamPracticeSet(BaseModel):
    set: ExamSetSummary
    questions: list[ExamQuestionOut]
    audio_tracks: list[ExamAudioTrack] = []
    reading_passages: list[ExamReadingPassageOut] = []
    question_assets: list[ExamQuestionAssetOut] = []


class ExamPracticeAnswerIn(BaseModel):
    question_id: int
    question_no: int | None = None
    answer: str = ""


class ExamPracticeSubmit(BaseModel):
    user_id: int
    module: Literal["listening", "reading"]
    book_no: int
    test_no: int
    answers: list[ExamPracticeAnswerIn]
