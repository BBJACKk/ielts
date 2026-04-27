from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.exam import (
    ExamPracticeSet,
    ExamPracticeSubmit,
    ExamQuestionList,
    ExamQuestionOut,
    ExamAudioTrack,
    ExamQuestionTypeSummary,
    ExamQualitySummary,
    ExamReadingPassageOut,
    ExamSetSummary,
)
from app.services.audio_service import find_audio_file, list_audio_tracks
from app.services.exam_service import (
    get_exam_question,
    get_exam_sets,
    get_quality_summary,
    get_random_exam_practice_set,
    get_question_type_summary,
    get_reading_passages,
    query_exam_questions,
    submit_exam_practice,
)

router = APIRouter(prefix="/exam", tags=["Exam"])


@router.get("/questions", response_model=ExamQuestionList)
def list_questions(
    module: str | None = Query(default=None, pattern="^(listening|reading)$"),
    book_no: int | None = None,
    test_no: int | None = None,
    question_type: str | None = None,
    has_answer: bool | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    total, items = query_exam_questions(
        db,
        module=module,
        book_no=book_no,
        test_no=test_no,
        question_type=question_type,
        has_answer=has_answer,
        skip=skip,
        limit=limit,
    )
    return {"total": total, "items": items}


@router.get("/random-set", response_model=ExamPracticeSet)
def random_practice_set(
    module: str = Query(pattern="^(listening|reading)$"),
    db: Session = Depends(get_db),
):
    chosen, questions = get_random_exam_practice_set(db, module)
    if not chosen or not questions:
        raise HTTPException(status_code=404, detail="No practice set found.")

    audio_tracks = []
    if module == "listening":
        audio_tracks = [
            {key: value for key, value in item.items() if key != "file_path"}
            for item in list_audio_tracks(chosen["book_no"], chosen["test_no"])
        ]
    reading_passages = []
    if module == "reading":
        reading_passages = get_reading_passages(chosen["book_no"], chosen["test_no"])
    return {
        "set": chosen,
        "questions": questions,
        "audio_tracks": audio_tracks,
        "reading_passages": reading_passages,
    }


@router.post("/submit-practice")
def submit_practice(data: ExamPracticeSubmit, db: Session = Depends(get_db)):
    try:
        return submit_exam_practice(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/questions/{question_id}", response_model=ExamQuestionOut)
def question_detail(question_id: int, db: Session = Depends(get_db)):
    question = get_exam_question(db, question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")
    return question


@router.get("/sets", response_model=list[ExamSetSummary])
def list_exam_sets(db: Session = Depends(get_db)):
    return get_exam_sets(db)


@router.get("/question-types", response_model=list[ExamQuestionTypeSummary])
def list_question_types(db: Session = Depends(get_db)):
    return get_question_type_summary(db)


@router.get("/reading-passages", response_model=list[ExamReadingPassageOut])
def reading_passages(book_no: int, test_no: int, passage_no: int | None = None):
    return get_reading_passages(book_no, test_no, passage_no)


@router.get("/quality", response_model=list[ExamQualitySummary])
def list_quality_summary(db: Session = Depends(get_db)):
    return get_quality_summary(db)


@router.get("/audio-tracks", response_model=list[ExamAudioTrack])
def audio_tracks(book_no: int, test_no: int | None = None):
    return [
        {key: value for key, value in item.items() if key != "file_path"}
        for item in list_audio_tracks(book_no, test_no)
    ]


@router.get("/audio/{book_no}/{test_no}/{part_no}")
def audio_file(book_no: int, test_no: int, part_no: int):
    path = find_audio_file(book_no, test_no, part_no)
    if path is None or not path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found.")
    return FileResponse(path, media_type="audio/mpeg", filename=path.name)
