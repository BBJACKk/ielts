"use client";

import { useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import {
  ExamAudioTrack,
  ExamQuestion,
  ExamSetSummary,
  getApiBaseUrl,
  getExamAudioTracks,
  getExamQuestions,
  getExamSets,
} from "@/services/exam";

type AnswerMap = Record<number, string>;

export default function ExamPracticePage() {
  const [sets, setSets] = useState<ExamSetSummary[]>([]);
  const [questions, setQuestions] = useState<ExamQuestion[]>([]);
  const [tracks, setTracks] = useState<ExamAudioTrack[]>([]);
  const [answers, setAnswers] = useState<AnswerMap>({});
  const [bookNo, setBookNo] = useState("20");
  const [testNo, setTestNo] = useState("1");
  const [module, setModule] = useState<"listening" | "reading">("listening");
  const [loading, setLoading] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  const apiBaseUrl = getApiBaseUrl();

  useEffect(() => {
    async function loadSets() {
      try {
        const data = await getExamSets();
        setSets(data);
      } catch {
        setError("Unable to load available exam sets.");
      }
    }
    loadSets();
  }, []);

  useEffect(() => {
    async function loadPracticeSet() {
      setLoading(true);
      setSubmitted(false);
      setAnswers({});
      setError("");

      try {
        const [questionData, audioData] = await Promise.all([
          getExamQuestions({
            book_no: Number(bookNo),
            test_no: Number(testNo),
            module,
            has_answer: true,
            limit: 200,
          }),
          module === "listening"
            ? getExamAudioTracks(Number(bookNo), Number(testNo))
            : Promise.resolve([]),
        ]);
        setQuestions(questionData.items);
        setTracks(audioData);
      } catch {
        setError("Unable to load this practice set.");
      } finally {
        setLoading(false);
      }
    }

    loadPracticeSet();
  }, [bookNo, module, testNo]);

  const books = useMemo(() => {
    return Array.from(new Set(sets.map((item) => item.book_no))).sort((a, b) => a - b);
  }, [sets]);

  const tests = useMemo(() => {
    return Array.from(
      new Set(
        sets
          .filter((item) => item.book_no === Number(bookNo))
          .filter((item) => item.module === module)
          .map((item) => item.test_no),
      ),
    ).sort((a, b) => a - b);
  }, [bookNo, module, sets]);

  const results = useMemo(() => {
    const rows = questions.map((question) => {
      const userAnswer = answers[question.id] ?? "";
      const correct = isCorrect(userAnswer, question.answer || "");
      return { question, userAnswer, correct };
    });
    return {
      rows,
      answered: rows.filter((row) => row.userAnswer.trim()).length,
      correct: rows.filter((row) => row.correct).length,
      wrong: rows.filter((row) => row.userAnswer.trim() && !row.correct),
    };
  }, [answers, questions]);

  function setAnswer(question: ExamQuestion, value: string) {
    setAnswers((current) => ({ ...current, [question.id]: value }));
  }

  function toggleMultiAnswer(question: ExamQuestion, value: string) {
    setAnswers((current) => {
      const existing = new Set((current[question.id] || "").split(/\s+/).filter(Boolean));
      if (existing.has(value)) {
        existing.delete(value);
      } else {
        existing.add(value);
      }
      return { ...current, [question.id]: Array.from(existing).sort().join(" ") };
    });
  }

  function resetPractice() {
    setAnswers({});
    setSubmitted(false);
  }

  return (
    <>
      <PageTitle
        title="Exam Practice"
        subtitle="Choose answers now, submit once, then review the result."
      />

      <SectionCard title="Practice Set">
        <div style={styles.filterGrid}>
          <label style={styles.field}>
            <span style={styles.label}>Book</span>
            <select className="input-modern" value={bookNo} onChange={(e) => setBookNo(e.target.value)}>
              {books.map((book) => (
                <option key={book} value={book}>
                  Cambridge {book}
                </option>
              ))}
            </select>
          </label>
          <label style={styles.field}>
            <span style={styles.label}>Test</span>
            <select className="input-modern" value={testNo} onChange={(e) => setTestNo(e.target.value)}>
              {tests.map((test) => (
                <option key={test} value={test}>
                  Test {test}
                </option>
              ))}
            </select>
          </label>
          <label style={styles.field}>
            <span style={styles.label}>Module</span>
            <select
              className="input-modern"
              value={module}
              onChange={(e) => setModule(e.target.value as "listening" | "reading")}
            >
              <option value="listening">Listening</option>
              <option value="reading">Reading</option>
            </select>
          </label>
          <div style={styles.actions}>
            <button className="secondary-btn" type="button" onClick={resetPractice}>
              Reset
            </button>
            <button className="primary-btn" type="button" onClick={() => setSubmitted(true)}>
              Submit
            </button>
          </div>
        </div>
      </SectionCard>

      {module === "listening" ? (
        <SectionCard title="Audio">
          <div style={styles.audioGrid}>
            {tracks.length ? (
              tracks.map((track) => (
                <div key={`${track.test_no}-${track.part_no}-${track.file_name}`} style={styles.audioItem}>
                  <strong>{track.label}</strong>
                  <audio controls src={resolveApiUrl(apiBaseUrl, track.url)} style={styles.audio} />
                </div>
              ))
            ) : (
              <span style={styles.muted}>No audio matched for this set.</span>
            )}
          </div>
        </SectionCard>
      ) : null}

      {submitted ? (
        <SectionCard title="Summary">
          <div style={styles.summaryGrid}>
            <div style={styles.summaryMetric}>
              <span>Score</span>
              <strong>
                {results.correct}/{questions.length}
              </strong>
            </div>
            <div style={styles.summaryMetric}>
              <span>Answered</span>
              <strong>
                {results.answered}/{questions.length}
              </strong>
            </div>
            <div style={styles.summaryMetric}>
              <span>Wrong</span>
              <strong>{results.wrong.length}</strong>
            </div>
          </div>

          {results.wrong.length ? (
            <div style={styles.wrongList}>
              {results.wrong.map(({ question, userAnswer }) => (
                <div key={question.id} style={styles.wrongItem}>
                  <strong>
                    Q{question.question_no}: {userAnswer || "blank"}
                  </strong>
                  <span>Correct: {question.answer}</span>
                </div>
              ))}
            </div>
          ) : (
            <div style={styles.muted}>No wrong answers in the submitted set.</div>
          )}
        </SectionCard>
      ) : null}

      {error ? <div style={styles.error}>{error}</div> : null}
      {loading ? <SectionCard title="Questions"><span style={styles.muted}>Loading...</span></SectionCard> : null}

      <div style={styles.questionList}>
        {questions.map((question) => (
          <QuestionPracticeCard
            key={question.id}
            question={question}
            value={answers[question.id] || ""}
            submitted={submitted}
            onChange={(value) => setAnswer(question, value)}
            onToggle={(value) => toggleMultiAnswer(question, value)}
          />
        ))}
      </div>
    </>
  );
}

function QuestionPracticeCard({
  question,
  value,
  submitted,
  onChange,
  onToggle,
}: {
  question: ExamQuestion;
  value: string;
  submitted: boolean;
  onChange: (value: string) => void;
  onToggle: (value: string) => void;
}) {
  const choices = getChoices(question);
  const multi = isMultiAnswer(question);
  const correct = isCorrect(value, question.answer || "");
  const selectedValues = new Set(value.split(/\s+/).filter(Boolean));

  return (
    <SectionCard title={`Q${question.question_no}`}>
      <div style={styles.questionMeta}>
        <span>
          Cambridge {question.book_no} Test {question.test_no}
        </span>
        <span>{question.part_or_passage}</span>
        <span>{(question.question_type || "unknown").replaceAll("_", " ")}</span>
      </div>

      <pre style={styles.questionText}>{question.question_text}</pre>

      {choices.length ? (
        <div style={styles.choiceGrid}>
          {choices.map((choice) => {
            const selected = multi ? selectedValues.has(choice) : value === choice;
            return (
              <button
                key={choice}
                type="button"
                style={{
                  ...styles.choiceButton,
                  borderColor: selected ? "#111827" : "#d1d5db",
                  background: selected ? "#f3f4f6" : "#ffffff",
                }}
                onClick={() => (multi ? onToggle(choice) : onChange(choice))}
              >
                {choice}
              </button>
            );
          })}
        </div>
      ) : (
        <input
          className="input-modern"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="Type your answer"
        />
      )}

      {submitted ? (
        <div style={correct ? styles.correctBox : styles.wrongBox}>
          <strong>{correct ? "Correct" : "Review"}</strong>
          <span>Your answer: {value || "blank"}</span>
          <span>Answer key: {question.answer || "No answer key"}</span>
        </div>
      ) : null}
    </SectionCard>
  );
}

function resolveApiUrl(baseUrl: string, path: string) {
  if (baseUrl.endsWith("/") && path.startsWith("/")) {
    return `${baseUrl.slice(0, -1)}${path}`;
  }
  if (!baseUrl.endsWith("/") && !path.startsWith("/")) {
    return `${baseUrl}/${path}`;
  }
  return `${baseUrl}${path}`;
}

function getChoices(question: ExamQuestion) {
  const answer = (question.answer || "").trim();
  const text = question.question_text || "";
  const upperAnswer = answer.toUpperCase();

  if (["TRUE", "FALSE", "NOT GIVEN"].includes(upperAnswer)) {
    return ["TRUE", "FALSE", "NOT GIVEN"];
  }
  if (["YES", "NO", "NOT GIVEN"].includes(upperAnswer)) {
    return ["YES", "NO", "NOT GIVEN"];
  }

  const letters = Array.from(
    new Set(
      Array.from(text.matchAll(/(?:^|\n)\s*([A-H])[\)._\s]/g))
        .map((match) => match[1])
        .filter(Boolean),
    ),
  );
  if (letters.length >= 2) {
    return letters.sort();
  }

  const answerLetters = answer.match(/\b[A-H]\b/g);
  if (answerLetters?.length) {
    const maxLetter = text.match(/A[-–]([A-H])/)?.[1] || (answerLetters.length > 2 ? "H" : "C");
    return "ABCDEFGH".slice(0, "ABCDEFGH".indexOf(maxLetter) + 1).split("");
  }

  return [];
}

function isMultiAnswer(question: ExamQuestion) {
  const text = `${question.question_text} ${question.instruction || ""}`.toLowerCase();
  const answer = (question.answer || "").toLowerCase();
  return answer.includes("in either order") || /\bchoose\s+(two|three|four)\b/.test(text);
}

function normalizeAnswer(value: string) {
  return value
    .toLowerCase()
    .replace(/[’']/g, "")
    .replace(/[^a-z0-9/ ]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function answerVariants(answer: string) {
  const normalized = answer.replace(/IN EITHER ORDER/gi, "").trim();
  return normalized
    .split(/\s+\/\s+|\/| or /i)
    .map((item) => normalizeAnswer(item))
    .filter(Boolean);
}

function isCorrect(userAnswer: string, correctAnswer: string) {
  if (!correctAnswer.trim()) {
    return false;
  }
  const user = normalizeAnswer(userAnswer);
  const correct = correctAnswer.toUpperCase();
  if (correct.includes("IN EITHER ORDER")) {
    const expected = Array.from(new Set(correct.match(/\b[A-H]\b/g) || [])).sort().join(" ");
    const actual = Array.from(new Set(userAnswer.toUpperCase().match(/\b[A-H]\b/g) || [])).sort().join(" ");
    return Boolean(expected) && expected === actual;
  }
  return answerVariants(correctAnswer).includes(user);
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
    gap: 8,
    alignItems: "end",
  },
  audioGrid: {
    display: "grid",
    gap: 12,
  },
  audioItem: {
    display: "grid",
    gap: 8,
  },
  audio: {
    width: "100%",
  },
  summaryGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
    gap: 10,
    marginBottom: 12,
  },
  summaryMetric: {
    display: "grid",
    gap: 6,
    padding: 12,
    border: "1px solid #d1d5db",
    borderRadius: 8,
    background: "#ffffff",
  },
  wrongList: {
    display: "grid",
    gap: 8,
  },
  wrongItem: {
    display: "grid",
    gap: 4,
    padding: 10,
    borderRadius: 8,
    border: "1px solid #fecaca",
    background: "#fef2f2",
    color: "#7f1d1d",
  },
  questionList: {
    display: "grid",
    gap: 18,
  },
  questionMeta: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
    color: "#4b5563",
    marginBottom: 10,
  },
  questionText: {
    margin: 0,
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
    lineHeight: 1.55,
    fontFamily: "Arial, Helvetica, sans-serif",
  },
  choiceGrid: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
    marginTop: 12,
  },
  choiceButton: {
    minWidth: 44,
    minHeight: 40,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    color: "#111827",
    fontWeight: 700,
  },
  correctBox: {
    display: "grid",
    gap: 4,
    marginTop: 12,
    padding: 10,
    borderRadius: 8,
    border: "1px solid #bbf7d0",
    background: "#ecfdf5",
    color: "#064e3b",
  },
  wrongBox: {
    display: "grid",
    gap: 4,
    marginTop: 12,
    padding: 10,
    borderRadius: 8,
    border: "1px solid #fecaca",
    background: "#fef2f2",
    color: "#7f1d1d",
  },
  muted: {
    color: "#6b7280",
  },
  error: {
    padding: 12,
    marginBottom: 20,
    borderRadius: 8,
    background: "#fee2e2",
    color: "#991b1b",
    border: "1px solid #fecaca",
  },
};
