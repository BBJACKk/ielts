"use client";

import { useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import {
  ExamQuestion,
  ExamQuestionTypeSummary,
  ExamQualitySummary,
  ExamSetSummary,
  getExamQuality,
  getExamQuestions,
  getExamQuestionTypes,
  getExamSets,
  getApiBaseUrl,
} from "@/services/exam";

const pageSize = 25;

function splitQuestionText(text: string) {
  const lines = text
    .replace(/\r\n/g, "\n")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  const title = lines[0]?.match(/^Questions?\s+\d+/i) ? lines[0] : "";
  const rest = title ? lines.slice(1) : lines;
  const instructionLines: string[] = [];
  const bodyLines: string[] = [];
  const instructionPattern =
    /^(Complete|Choose|Write|Label|Look|Listen|Do|Which|Match|NO MORE|ONE WORD|TWO WORDS|THREE WORDS)/i;

  for (const line of rest) {
    if (bodyLines.length === 0 && instructionLines.length < 4 && instructionPattern.test(line)) {
      instructionLines.push(line);
      continue;
    }
    bodyLines.push(line);
  }

  return { title, instructions: instructionLines, body: bodyLines };
}

function questionSummary(question: ExamQuestion) {
  const { title, body } = splitQuestionText(question.question_text);
  return body[0] || title || "Untitled question";
}

function ExamPaperText({ text }: { text: string }) {
  const { title, instructions, body } = splitQuestionText(text);

  return (
    <div style={styles.paper}>
      {title ? <div style={styles.paperTitle}>{title}</div> : null}
      {instructions.length ? (
        <div style={styles.paperInstruction}>
          {instructions.map((line) => (
            <div key={line}>{line}</div>
          ))}
        </div>
      ) : null}
      <div style={styles.paperBody}>
        {body.map((line, index) => {
          const isBullet = /^([•-])\s+/.test(line);
          const isHeading =
            !isBullet &&
            line.length <= 70 &&
            !/\d/.test(line.slice(0, 12)) &&
            !/[.!?]$/.test(line);

          return (
            <div
              key={`${line}-${index}`}
              style={{
                ...styles.paperLine,
                ...(isBullet ? styles.paperBullet : null),
                ...(isHeading ? styles.paperHeading : null),
              }}
            >
              {line}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default function ExamPage() {
  const [sets, setSets] = useState<ExamSetSummary[]>([]);
  const [types, setTypes] = useState<ExamQuestionTypeSummary[]>([]);
  const [quality, setQuality] = useState<ExamQualitySummary[]>([]);
  const [questions, setQuestions] = useState<ExamQuestion[]>([]);
  const [selectedQuestion, setSelectedQuestion] = useState<ExamQuestion | null>(null);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [module, setModule] = useState("");
  const [bookNo, setBookNo] = useState("");
  const [testNo, setTestNo] = useState("");
  const [questionType, setQuestionType] = useState("");
  const [answerFilter, setAnswerFilter] = useState("");
  const [page, setPage] = useState(0);
  const apiBaseUrl = getApiBaseUrl();

  useEffect(() => {
    async function loadMeta() {
      try {
        const [setData, typeData, qualityData] = await Promise.all([
          getExamSets(),
          getExamQuestionTypes(),
          getExamQuality(),
        ]);
        setSets(setData);
        setTypes(typeData);
        setQuality(qualityData);
      } catch {
        setError(`Unable to load question bank metadata from ${apiBaseUrl}.`);
      }
    }

    loadMeta();
  }, []);

  useEffect(() => {
    async function loadQuestions() {
      setLoading(true);
      setError("");

      try {
        const data = await getExamQuestions({
          module: module || undefined,
          book_no: bookNo ? Number(bookNo) : undefined,
          test_no: testNo ? Number(testNo) : undefined,
          question_type: questionType || undefined,
          has_answer: answerFilter === "" ? undefined : answerFilter === "true",
          skip: page * pageSize,
          limit: pageSize,
        });
        setQuestions(data.items);
        setTotal(data.total);
        setSelectedQuestion((current) => {
          if (current && data.items.some((item) => item.id === current.id)) {
            return current;
          }
          return data.items[0] ?? null;
        });
      } catch {
        setError(`Unable to load questions from ${apiBaseUrl}.`);
      } finally {
        setLoading(false);
      }
    }

    loadQuestions();
  }, [answerFilter, bookNo, module, page, questionType, testNo]);

  const books = useMemo(() => {
    return Array.from(new Set(sets.map((item) => item.book_no))).sort((a, b) => a - b);
  }, [sets]);

  const tests = useMemo(() => {
    return Array.from(
      new Set(
        sets
          .filter((item) => !bookNo || item.book_no === Number(bookNo))
          .filter((item) => !module || item.module === module)
          .map((item) => item.test_no),
      ),
    ).sort((a, b) => a - b);
  }, [bookNo, module, sets]);

  const filteredTypes = useMemo(() => {
    return types
      .filter((item) => !module || item.module === module)
      .map((item) => item.question_type)
      .filter((type): type is string => Boolean(type))
      .filter((type, index, list) => list.indexOf(type) === index)
      .sort();
  }, [module, types]);

  const filteredSets = useMemo(() => {
    return sets
      .filter((item) => !module || item.module === module)
      .filter((item) => !bookNo || item.book_no === Number(bookNo))
      .filter((item) => !testNo || item.test_no === Number(testNo));
  }, [bookNo, module, sets, testNo]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  const reviewTotals = useMemo(() => {
    return quality.reduce(
      (acc, item) => {
        acc.total += item.total_count;
        acc.answered += item.answered_count;
        acc.missingAnswers += item.missing_answer_count;
        acc.needsReview += item.needs_review_count;
        return acc;
      },
      { total: 0, answered: 0, missingAnswers: 0, needsReview: 0 },
    );
  }, [quality]);

  function resetPage(update: () => void) {
    setPage(0);
    update();
  }

  function clearFilters() {
    setModule("");
    setBookNo("");
    setTestNo("");
    setQuestionType("");
    setAnswerFilter("");
    setPage(0);
  }

  function showNeedsReview(book?: number) {
    setModule("");
    setBookNo(book ? String(book) : "");
    setTestNo("");
    setQuestionType("needs_review");
    setAnswerFilter("");
    setPage(0);
  }

  function showMissingAnswers(book?: number) {
    setModule("");
    setBookNo(book ? String(book) : "");
    setTestNo("");
    setQuestionType("");
    setAnswerFilter("false");
    setPage(0);
  }

  return (
    <>
      <PageTitle
        title="Question Bank"
        subtitle={`Browse imported Cambridge IELTS reading and listening questions. API: ${apiBaseUrl}`}
      />

      <SectionCard title="Filters">
        <div style={styles.filterGrid}>
          <label style={styles.field}>
            <span style={styles.label}>Module</span>
            <select
              className="input-modern"
              value={module}
              onChange={(e) => resetPage(() => setModule(e.target.value))}
            >
              <option value="">All modules</option>
              <option value="reading">Reading</option>
              <option value="listening">Listening</option>
            </select>
          </label>

          <label style={styles.field}>
            <span style={styles.label}>Book</span>
            <select
              className="input-modern"
              value={bookNo}
              onChange={(e) => resetPage(() => setBookNo(e.target.value))}
            >
              <option value="">All books</option>
              {books.map((book) => (
                <option key={book} value={book}>
                  Cambridge {book}
                </option>
              ))}
            </select>
          </label>

          <label style={styles.field}>
            <span style={styles.label}>Test</span>
            <select
              className="input-modern"
              value={testNo}
              onChange={(e) => resetPage(() => setTestNo(e.target.value))}
            >
              <option value="">All tests</option>
              {tests.map((test) => (
                <option key={test} value={test}>
                  Test {test}
                </option>
              ))}
            </select>
          </label>

          <label style={styles.field}>
            <span style={styles.label}>Question type</span>
            <select
              className="input-modern"
              value={questionType}
              onChange={(e) => resetPage(() => setQuestionType(e.target.value))}
            >
              <option value="">All types</option>
              {filteredTypes.map((type) => (
                <option key={type} value={type}>
                  {type.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>

          <label style={styles.field}>
            <span style={styles.label}>Answer key</span>
            <select
              className="input-modern"
              value={answerFilter}
              onChange={(e) => resetPage(() => setAnswerFilter(e.target.value))}
            >
              <option value="">All questions</option>
              <option value="true">With answers</option>
              <option value="false">Without answers</option>
            </select>
          </label>

          <div style={styles.actions}>
            <button className="secondary-btn" type="button" onClick={clearFilters}>
              Clear
            </button>
          </div>
        </div>
      </SectionCard>

      {error ? <div style={styles.error}>{error}</div> : null}

      <SectionCard title="Review Queue">
        <div style={styles.reviewHeader}>
          <button type="button" style={styles.reviewMetric} onClick={() => clearFilters()}>
            <span>Total questions</span>
            <strong>{reviewTotals.total}</strong>
          </button>
          <button
            type="button"
            style={styles.reviewMetric}
            onClick={() => {
              setQuestionType("");
              setAnswerFilter("true");
              setPage(0);
            }}
          >
            <span>Answer keys</span>
            <strong>{reviewTotals.answered}</strong>
          </button>
          <button type="button" style={styles.reviewMetric} onClick={() => showMissingAnswers()}>
            <span>Missing answers</span>
            <strong>{reviewTotals.missingAnswers}</strong>
          </button>
          <button type="button" style={styles.reviewMetric} onClick={() => showNeedsReview()}>
            <span>Needs review</span>
            <strong>{reviewTotals.needsReview}</strong>
          </button>
        </div>

        <div style={styles.qualityGrid}>
          {quality.map((item) => (
            <div key={item.book_no} style={styles.qualityItem}>
              <div>
                <strong>Cambridge {item.book_no}</strong>
                <span style={styles.muted}>
                  {item.answered_count}/{item.total_count} answers
                </span>
              </div>
              <div style={styles.qualityActions}>
                <button
                  className="secondary-btn"
                  type="button"
                  onClick={() => showMissingAnswers(item.book_no)}
                >
                  Missing {item.missing_answer_count}
                </button>
                <button
                  className="secondary-btn"
                  type="button"
                  onClick={() => showNeedsReview(item.book_no)}
                >
                  Review {item.needs_review_count}
                </button>
              </div>
            </div>
          ))}
        </div>
      </SectionCard>

      <div style={styles.summaryGrid}>
        <SectionCard title="Sets">
          <div style={styles.setGrid}>
            {filteredSets.slice(0, 12).map((item) => (
              <button
                key={`${item.book_no}-${item.test_no}-${item.module}`}
                type="button"
                style={styles.setButton}
                onClick={() => {
                  setModule(item.module);
                  setBookNo(String(item.book_no));
                  setTestNo(String(item.test_no));
                  setPage(0);
                }}
              >
                <strong>
                  C{item.book_no} Test {item.test_no}
                </strong>
                <span>{item.module}</span>
                <small>
                  {item.question_count} questions · {item.answered_count} answers
                </small>
              </button>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Question Types">
          <div style={styles.typeList}>
            {types
              .filter((item) => !module || item.module === module)
              .slice(0, 10)
              .map((item) => (
                <button
                  key={`${item.module}-${item.question_type}`}
                  type="button"
                  style={styles.typeButton}
                  onClick={() => {
                    setModule(item.module);
                    setQuestionType(item.question_type ?? "");
                    setPage(0);
                  }}
                >
                  <span>{(item.question_type || "unknown").replaceAll("_", " ")}</span>
                  <strong>{item.question_count}</strong>
                </button>
              ))}
          </div>
        </SectionCard>
      </div>

      <div style={styles.contentGrid}>
        <SectionCard title={`Questions (${total})`}>
          <div style={styles.toolbar}>
            <span style={styles.muted}>
              Page {page + 1} of {totalPages}
            </span>
            <div style={styles.pager}>
              <button
                className="secondary-btn"
                type="button"
                disabled={page === 0 || loading}
                onClick={() => setPage((value) => Math.max(0, value - 1))}
              >
                Previous
              </button>
              <button
                className="secondary-btn"
                type="button"
                disabled={page + 1 >= totalPages || loading}
                onClick={() => setPage((value) => value + 1)}
              >
                Next
              </button>
            </div>
          </div>

          {loading ? <div style={styles.muted}>Loading questions...</div> : null}

          <div style={styles.questionList}>
            {questions.map((question) => (
              <button
                key={question.id}
                type="button"
                style={{
                  ...styles.questionButton,
                  borderColor:
                    selectedQuestion?.id === question.id ? "#111827" : "#d1d5db",
                }}
                onClick={() => setSelectedQuestion(question)}
              >
                <div style={styles.questionMeta}>
                  <strong>
                    C{question.book_no} T{question.test_no} · Q{question.question_no}
                  </strong>
                  <span>{question.module}</span>
                </div>
                <div style={styles.questionText}>{questionSummary(question)}</div>
                <div style={styles.badges}>
                  <span style={styles.badge}>
                    {(question.question_type || "unknown").replaceAll("_", " ")}
                  </span>
                  {question.has_answer ? <span style={styles.badge}>answer key</span> : null}
                </div>
              </button>
            ))}
          </div>
        </SectionCard>

        <SectionCard title="Preview">
          {selectedQuestion ? (
            <div style={styles.preview}>
              <div style={styles.previewHeader}>
                <strong>
                  Cambridge {selectedQuestion.book_no}, Test {selectedQuestion.test_no}
                </strong>
                <span>
                  {selectedQuestion.module} · {selectedQuestion.part_or_passage || "Section"}
                </span>
              </div>

              <div style={styles.previewMeta}>
                <span>Q{selectedQuestion.question_no}</span>
                <span>{(selectedQuestion.question_type || "unknown").replaceAll("_", " ")}</span>
                {selectedQuestion.source_page ? (
                  <span>Page {selectedQuestion.source_page}</span>
                ) : null}
              </div>

              {selectedQuestion.instruction ? (
                <div style={styles.instruction}>{selectedQuestion.instruction}</div>
              ) : null}

              <ExamPaperText text={selectedQuestion.question_text} />

              <div style={styles.answerBox}>
                <strong>Answer</strong>
                <span>{selectedQuestion.answer || "No answer key in imported file"}</span>
              </div>
            </div>
          ) : (
            <div style={styles.muted}>Select a question to preview it.</div>
          )}
        </SectionCard>
      </div>
    </>
  );
}

const styles: Record<string, React.CSSProperties> = {
  filterGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
    gap: 12,
    alignItems: "end",
  },
  field: {
    display: "grid",
    gap: 6,
  },
  label: {
    fontSize: 13,
    fontWeight: 700,
    color: "#374151",
  },
  actions: {
    display: "flex",
    alignItems: "end",
  },
  error: {
    padding: 12,
    marginBottom: 20,
    borderRadius: 8,
    background: "#fee2e2",
    color: "#991b1b",
    border: "1px solid #fecaca",
  },
  summaryGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(min(320px, 100%), 1fr))",
    gap: 20,
  },
  reviewHeader: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
    gap: 10,
    marginBottom: 14,
  },
  reviewMetric: {
    display: "grid",
    gap: 6,
    textAlign: "left",
    padding: 12,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    color: "#111827",
  },
  qualityGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
    gap: 10,
  },
  qualityItem: {
    display: "grid",
    gap: 10,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #e5e7eb",
    background: "#f8fafc",
  },
  qualityActions: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
  },
  setGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
    gap: 10,
  },
  setButton: {
    display: "grid",
    gap: 4,
    textAlign: "left",
    padding: 12,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    color: "#111827",
  },
  typeList: {
    display: "grid",
    gap: 8,
  },
  typeButton: {
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    textAlign: "left",
  },
  contentGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(min(340px, 100%), 1fr))",
    gap: 20,
  },
  toolbar: {
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    alignItems: "center",
    marginBottom: 12,
  },
  pager: {
    display: "flex",
    gap: 8,
  },
  muted: {
    color: "#6b7280",
  },
  questionList: {
    display: "grid",
    gap: 10,
  },
  questionButton: {
    display: "grid",
    gap: 8,
    width: "100%",
    textAlign: "left",
    padding: 12,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    color: "#111827",
  },
  questionMeta: {
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    color: "#374151",
  },
  questionText: {
    color: "#111827",
    lineHeight: 1.45,
  },
  badges: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
  },
  badge: {
    padding: "4px 8px",
    borderRadius: 999,
    background: "#eef2ff",
    color: "#3730a3",
    fontSize: 12,
  },
  preview: {
    display: "grid",
    gap: 14,
  },
  previewHeader: {
    display: "grid",
    gap: 4,
  },
  previewMeta: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
    color: "#4b5563",
  },
  instruction: {
    padding: 12,
    borderRadius: 8,
    background: "#f8fafc",
    border: "1px solid #e5e7eb",
    lineHeight: 1.5,
  },
  pre: {
    margin: 0,
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
    lineHeight: 1.6,
    fontFamily: "Arial, Helvetica, sans-serif",
  },
  paper: {
    display: "grid",
    gap: 14,
    padding: 18,
    borderRadius: 8,
    border: "1px solid #e5e7eb",
    background: "#ffffff",
    color: "#111827",
  },
  paperTitle: {
    fontSize: 18,
    fontWeight: 800,
    letterSpacing: 0,
  },
  paperInstruction: {
    display: "grid",
    gap: 4,
    padding: 12,
    borderLeft: "4px solid #111827",
    background: "#f8fafc",
    lineHeight: 1.55,
    fontWeight: 600,
  },
  paperBody: {
    display: "grid",
    gap: 7,
    lineHeight: 1.65,
  },
  paperLine: {
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
  },
  paperBullet: {
    paddingLeft: 16,
  },
  paperHeading: {
    marginTop: 8,
    fontWeight: 800,
  },
  answerBox: {
    display: "grid",
    gap: 6,
    padding: 12,
    borderRadius: 8,
    background: "#ecfdf5",
    color: "#064e3b",
    border: "1px solid #bbf7d0",
  },
};
