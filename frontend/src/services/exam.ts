import api, { API_BASE_URL } from "./api";

export interface ExamQuestion {
  id: number;
  book_no: number;
  test_no: number;
  module: "listening" | "reading";
  part_or_passage?: string | null;
  question_no: number;
  question_type?: string | null;
  instruction?: string | null;
  question_text: string;
  options?: string | null;
  answer?: string | null;
  has_answer: boolean;
  source_page?: number | null;
  source_file?: string | null;
}

export interface ExamQuestionList {
  total: number;
  items: ExamQuestion[];
}

export function getApiBaseUrl() {
  return API_BASE_URL;
}

export interface ExamSetSummary {
  book_no: number;
  test_no: number;
  module: "listening" | "reading";
  question_count: number;
  answered_count: number;
}

export interface ExamQuestionTypeSummary {
  module: "listening" | "reading";
  question_type?: string | null;
  question_count: number;
}

export interface ExamQualitySummary {
  book_no: number;
  total_count: number;
  answered_count: number;
  missing_answer_count: number;
  needs_review_count: number;
}

export interface ExamAudioTrack {
  book_no: number;
  test_no: number;
  part_no: number;
  label: string;
  url: string;
  file_name: string;
}

export interface ExamReadingPassage {
  book_no: number;
  test_no: number;
  passage_no: number;
  title?: string | null;
  passage_text: string;
  source_page?: number | null;
  source_file?: string | null;
}

export interface ExamQuestionAsset {
  book_no: number;
  test_no: number;
  module: "listening" | "reading";
  question_type?: string | null;
  question_start: number;
  question_end: number;
  source_page?: number | null;
  source_file?: string | null;
  file_name: string;
  url: string;
}

export interface ExamPracticeSet {
  set: ExamSetSummary;
  questions: ExamQuestion[];
  audio_tracks: ExamAudioTrack[];
  reading_passages: ExamReadingPassage[];
  question_assets: ExamQuestionAsset[];
}

export interface ExamPracticeAnswer {
  question_id: number;
  question_no?: number;
  answer: string;
}

export interface ExamPracticeSubmitPayload {
  user_id: number;
  module: "listening" | "reading";
  book_no: number;
  test_no: number;
  answers: ExamPracticeAnswer[];
}

export interface ExamQuestionParams {
  module?: string;
  book_no?: number;
  test_no?: number;
  question_type?: string;
  has_answer?: boolean;
  skip?: number;
  limit?: number;
}

export async function getExamQuestions(params: ExamQuestionParams = {}) {
  const res = await api.get<ExamQuestionList>("/exam/questions", { params });
  return res.data;
}

export async function getExamSets() {
  const res = await api.get<ExamSetSummary[]>("/exam/sets");
  return res.data;
}

export async function getExamQuestionTypes() {
  const res = await api.get<ExamQuestionTypeSummary[]>("/exam/question-types");
  return res.data;
}

export async function getExamQuality() {
  const res = await api.get<ExamQualitySummary[]>("/exam/quality");
  return res.data;
}

export async function getExamAudioTracks(bookNo: number, testNo?: number) {
  const res = await api.get<ExamAudioTrack[]>("/exam/audio-tracks", {
    params: { book_no: bookNo, test_no: testNo },
  });
  return res.data;
}

export async function getReadingPassages(bookNo: number, testNo: number, passageNo?: number) {
  const res = await api.get<ExamReadingPassage[]>("/exam/reading-passages", {
    params: { book_no: bookNo, test_no: testNo, passage_no: passageNo },
  });
  return res.data;
}

export async function getQuestionAssets(
  bookNo: number,
  testNo: number,
  module?: "listening" | "reading",
) {
  const res = await api.get<ExamQuestionAsset[]>("/exam/question-assets", {
    params: { book_no: bookNo, test_no: testNo, module },
  });
  return res.data;
}

export async function getRandomExamSet(module: "listening" | "reading") {
  const res = await api.get<ExamPracticeSet>("/exam/random-set", {
    params: { module },
  });
  return res.data;
}

export async function submitExamPractice(payload: ExamPracticeSubmitPayload) {
  const res = await api.post("/exam/submit-practice", payload);
  return res.data;
}
