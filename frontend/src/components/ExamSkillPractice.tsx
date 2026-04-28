"use client";

import { useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import {
  ExamAudioTrack,
  ExamQuestion,
  ExamQuestionAsset,
  ExamReadingPassage,
  getApiBaseUrl,
  getExamAudioTracks,
  getExamQuestions,
  getQuestionAssets,
  getRandomExamSet,
  getReadingPassages,
  submitExamPractice,
} from "@/services/exam";

type ModuleType = "listening" | "reading";
type AnswerMap = Record<number, string>;
type ChoiceItem = { label: string; text: string };

interface PracticeResult {
  raw_score: number;
  estimated_raw_score?: number;
  band_score: number;
  total_questions: number;
  scored_questions?: number;
  unscored_count?: number;
  answered_count: number;
  correct_count: number;
  wrong_count: number;
  level_summary: string;
  strengths: string[];
  weaknesses: string[];
  next_steps: string[];
  daily_plan: {
    focus_module: string;
    summary: string;
    tasks: string[];
    review_tip: string;
  };
  ai_feedback_used?: boolean;
  results: Array<{
    question_id: number;
    question_no: number;
    question_type?: string | null;
    user_answer: string;
    correct_answer?: string | null;
    correct: boolean;
    scored?: boolean;
  }>;
}

export default function ExamSkillPractice({
  module,
  title,
  subtitle,
}: {
  module: ModuleType;
  title: string;
  subtitle: string;
}) {
  const [userId, setUserId] = useState<number | null>(null);
  const [bookNo, setBookNo] = useState<number | null>(null);
  const [testNo, setTestNo] = useState<number | null>(null);
  const [questions, setQuestions] = useState<ExamQuestion[]>([]);
  const [tracks, setTracks] = useState<ExamAudioTrack[]>([]);
  const [readingPassages, setReadingPassages] = useState<ExamReadingPassage[]>([]);
  const [questionAssets, setQuestionAssets] = useState<ExamQuestionAsset[]>([]);
  const [activePassageNo, setActivePassageNo] = useState(1);
  const [answers, setAnswers] = useState<AnswerMap>({});
  const [result, setResult] = useState<PracticeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const apiBaseUrl = getApiBaseUrl();

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const fromQuery = Number(params.get("user_id") || "");
    const fromStorage = Number(window.localStorage.getItem("ielts:userId") || "");
    const initial = fromQuery || fromStorage || 1;
    setUserId(initial);
    window.localStorage.setItem("ielts:userId", String(initial));
  }, []);

  useEffect(() => {
    if (!userId) return;
    void loadInitialSet();
  }, [module, userId]);

  async function loadInitialSet() {
    if (!userId) return;
    const storageKey = setStorageKey(module, userId);
    const saved = readSavedSet(storageKey);
    if (saved) {
      await loadExactSet(saved.book_no, saved.test_no);
      return;
    }
    await loadRandomSet(storageKey);
  }

  async function loadExactSet(nextBookNo: number, nextTestNo: number) {
    setLoading(true);
    setError("");
    setResult(null);
    setAnswers({});
    try {
      const [questionData, audioData] = await Promise.all([
        getExamQuestions({
          module,
          book_no: nextBookNo,
          test_no: nextTestNo,
          has_answer: true,
          limit: 200,
        }),
        module === "listening" ? getExamAudioTracks(nextBookNo, nextTestNo) : Promise.resolve([]),
      ]);
      const passageData =
        module === "reading" ? await getReadingPassages(nextBookNo, nextTestNo) : [];
      const assetData = await getQuestionAssets(nextBookNo, nextTestNo, module);
      setBookNo(nextBookNo);
      setTestNo(nextTestNo);
      setQuestions(questionData.items);
      setTracks(audioData);
      setReadingPassages(passageData);
      setQuestionAssets(assetData);
      setActivePassageNo(passageData[0]?.passage_no || 1);
    } catch {
      setError("Unable to load this practice set.");
    } finally {
      setLoading(false);
    }
  }

  async function loadRandomSet(storageKey = userId ? setStorageKey(module, userId) : "") {
    if (!userId) return;
    setLoading(true);
    setError("");
    setResult(null);
    setAnswers({});
    try {
      const data = await getRandomExamSet(module);
      setBookNo(data.set.book_no);
      setTestNo(data.set.test_no);
      setQuestions(data.questions);
      setTracks(data.audio_tracks || []);
      setReadingPassages(data.reading_passages || []);
      setQuestionAssets(data.question_assets || []);
      setActivePassageNo(data.reading_passages?.[0]?.passage_no || 1);
      if (storageKey) {
        window.localStorage.setItem(
          storageKey,
          JSON.stringify({ book_no: data.set.book_no, test_no: data.set.test_no }),
        );
      }
    } catch {
      setError("Unable to load a random practice set.");
    } finally {
      setLoading(false);
    }
  }

  function updateUserId(nextUserId: number) {
    setUserId(nextUserId);
    window.localStorage.setItem("ielts:userId", String(nextUserId));
  }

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

  async function handleSubmit() {
    if (!userId || !bookNo || !testNo || !questions.length) return;
    setSubmitting(true);
    setError("");
    try {
      const data = await submitExamPractice({
        user_id: userId,
        module,
        book_no: bookNo,
        test_no: testNo,
        answers: questions.map((question) => ({
          question_id: question.id,
          question_no: question.question_no,
          answer: answers[question.id] || "",
        })),
      });
      setResult(data);
    } catch {
      setError("Unable to submit this practice set. Please check the user ID and backend API.");
    } finally {
      setSubmitting(false);
    }
  }

  const resultByQuestionId = useMemo(() => {
    const rows = result?.results || [];
    return new Map(rows.map((item) => [item.question_id, item]));
  }, [result]);

  const answeredCount = useMemo(
    () => Object.values(answers).filter((item) => item.trim()).length,
    [answers],
  );

  return (
    <>
      <PageTitle title={title} subtitle={subtitle} />

      {error ? <div style={styles.error}>{error}</div> : null}

      <SectionCard title="Practice Set">
        <div style={styles.toolbar}>
          <label style={styles.field}>
            <span style={styles.label}>User ID</span>
            <input
              className="input-modern"
              type="number"
              value={userId ?? ""}
              min={1}
              onChange={(event) => updateUserId(Number(event.target.value))}
            />
          </label>
          <div style={styles.setInfo}>
            <strong>{bookNo && testNo ? `Cambridge ${bookNo} Test ${testNo}` : "Loading set"}</strong>
            <span>{answeredCount}/{questions.length || 40} answered</span>
          </div>
          <div style={styles.actions}>
            <button className="secondary-btn" type="button" onClick={() => loadRandomSet()} disabled={loading}>
              New random set
            </button>
            <button className="secondary-btn" type="button" onClick={() => setAnswers({})} disabled={loading}>
              Clear
            </button>
            <button className="primary-btn" type="button" onClick={handleSubmit} disabled={loading || submitting}>
              {submitting ? "AI judging..." : "Submit"}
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

      {result ? <ResultPanel result={result} /> : null}

      {loading ? (
        <SectionCard title="Questions">
          <span style={styles.muted}>Loading questions...</span>
        </SectionCard>
      ) : null}

      {module === "reading" ? (
        <div style={styles.readingShell}>
          <ReadingPassagePanel
            passages={readingPassages}
            activePassageNo={activePassageNo}
            onSelect={setActivePassageNo}
          />
          <div style={styles.questionList}>
            {questions.map((question) => (
              <QuestionCard
                key={question.id}
                question={question}
                asset={assetForQuestion(questionAssets, question)}
                apiBaseUrl={apiBaseUrl}
                value={answers[question.id] || ""}
                result={resultByQuestionId.get(question.id)}
                onChange={(value) => setAnswer(question, value)}
                onToggle={(value) => toggleMultiAnswer(question, value)}
                onFocusPassage={() => setActivePassageNo(passageNoForQuestion(question))}
              />
            ))}
          </div>
        </div>
      ) : (
        <div style={styles.questionList}>
          {questions.map((question) => (
            <QuestionCard
              key={question.id}
              question={question}
              asset={assetForQuestion(questionAssets, question)}
              apiBaseUrl={apiBaseUrl}
              value={answers[question.id] || ""}
              result={resultByQuestionId.get(question.id)}
              onChange={(value) => setAnswer(question, value)}
              onToggle={(value) => toggleMultiAnswer(question, value)}
            />
          ))}
        </div>
      )}
    </>
  );
}

function ReadingPassagePanel({
  passages,
  activePassageNo,
  onSelect,
}: {
  passages: ExamReadingPassage[];
  activePassageNo: number;
  onSelect: (passageNo: number) => void;
}) {
  const active = passages.find((item) => item.passage_no === activePassageNo) || passages[0];

  return (
    <section style={styles.passagePanel}>
      <div style={styles.passageTabs}>
        {passages.map((passage) => (
          <button
            key={passage.passage_no}
            type="button"
            style={{
              ...styles.passageTab,
              background: passage.passage_no === active?.passage_no ? "#111827" : "#ffffff",
              color: passage.passage_no === active?.passage_no ? "#ffffff" : "#111827",
            }}
            onClick={() => onSelect(passage.passage_no)}
          >
            Passage {passage.passage_no}
          </button>
        ))}
      </div>
      {active ? (
        <article style={styles.passageArticle}>
          <h2 style={styles.passageTitle}>{active.title || `Reading Passage ${active.passage_no}`}</h2>
          <div style={styles.passageText}>{active.passage_text}</div>
        </article>
      ) : (
        <div style={styles.passageEmpty}>
          Reading passage text is not available for this set yet.
        </div>
      )}
    </section>
  );
}

function ResultPanel({ result }: { result: PracticeResult }) {
  return (
    <SectionCard title="AI Diagnosis">
      <div style={styles.summaryGrid}>
        <Metric
          label="Score"
          value={`${result.raw_score}/${result.scored_questions || result.total_questions}`}
        />
        <Metric label="Est. raw" value={`${result.estimated_raw_score ?? result.raw_score}/40`} />
        <Metric label="Band" value={String(result.band_score)} />
        <Metric
          label="Review"
          value={
            result.unscored_count
              ? `${result.wrong_count} wrong, ${result.unscored_count} unscored`
              : String(result.wrong_count)
          }
        />
        <Metric label="AI" value={result.ai_feedback_used ? "Zhipu" : "Fallback"} />
      </div>
      <p style={styles.level}>{result.level_summary}</p>
      <InsightList title="Strengths" items={result.strengths} />
      <InsightList title="Weaknesses" items={result.weaknesses} />
      <InsightList title="Next Steps" items={result.next_steps} />
      <div style={styles.planBox}>
        <strong>{result.daily_plan.summary}</strong>
        <ul>
          {result.daily_plan.tasks.map((task) => (
            <li key={task}>{task}</li>
          ))}
        </ul>
        <span>{result.daily_plan.review_tip}</span>
      </div>
    </SectionCard>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div style={styles.metric}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function InsightList({ title, items }: { title: string; items: string[] }) {
  return (
    <div style={styles.insight}>
      <strong>{title}</strong>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

function QuestionCard({
  question,
  asset,
  apiBaseUrl,
  value,
  result,
  onChange,
  onToggle,
  onFocusPassage,
}: {
  question: ExamQuestion;
  asset?: ExamQuestionAsset;
  apiBaseUrl: string;
  value: string;
  result?: PracticeResult["results"][number];
  onChange: (value: string) => void;
  onToggle: (value: string) => void;
  onFocusPassage?: () => void;
}) {
  const choices = getChoiceItems(question);
  const multi = isMultiAnswer(question);
  const selectedValues = new Set(value.split(/\s+/).filter(Boolean));
  const optionBank = choices.filter((choice) => choice.text !== choice.label);

  return (
    <SectionCard title={`Q${question.question_no}`}>
      <div style={styles.questionMeta}>
        <span>{question.part_or_passage}</span>
        <span>{(question.question_type || "question").replaceAll("_", " ")}</span>
        {onFocusPassage ? (
          <button type="button" style={styles.inlineLink} onClick={onFocusPassage}>
            Show passage
          </button>
        ) : null}
      </div>
      <pre style={styles.questionText}>{cleanExamText(question.question_text)}</pre>

      {asset && question.question_no === asset.question_start ? (
        <div style={styles.assetFrame}>
          <img
            src={resolveApiUrl(apiBaseUrl, asset.url)}
            alt={`Cambridge ${asset.book_no} Test ${asset.test_no} Questions ${asset.question_start}-${asset.question_end}`}
            style={styles.assetImage}
          />
        </div>
      ) : null}

      {optionBank.length ? (
        <div style={styles.optionBank}>
          {optionBank.map((choice) => (
            <span key={`bank-${choice.label}`} style={styles.optionBankItem}>
              <strong>{choice.label}</strong>
              {choice.text}
            </span>
          ))}
        </div>
      ) : null}

      {choices.length ? (
        <div style={styles.choiceGrid}>
          {choices.map((choice) => {
            const selected = multi ? selectedValues.has(choice.label) : value === choice.label;
            return (
              <button
                key={choice.label}
                type="button"
                style={{
                  ...styles.choiceButton,
                  borderColor: selected ? "#111827" : "#d1d5db",
                  background: selected ? "#eef2ff" : "#ffffff",
                }}
                onClick={() => (multi ? onToggle(choice.label) : onChange(choice.label))}
              >
                {choice.text === choice.label ? choice.label : `${choice.label}. ${choice.text}`}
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

      {result ? (
        <div style={!result.scored ? styles.unscoredBox : result.correct ? styles.correctBox : styles.wrongBox}>
          <strong>{!result.scored ? "Not scored" : result.correct ? "Correct" : "Review"}</strong>
          <span>Your answer: {result.user_answer || "blank"}</span>
          <span>
            Answer key:{" "}
            {!result.scored ? "needs manual review" : result.correct_answer || "-"}
          </span>
        </div>
      ) : null}
    </SectionCard>
  );
}

function setStorageKey(module: ModuleType, userId: number) {
  return `ielts:${module}:first-random-set:${userId}`;
}

function readSavedSet(key: string) {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (Number(parsed.book_no) && Number(parsed.test_no)) {
      return { book_no: Number(parsed.book_no), test_no: Number(parsed.test_no) };
    }
  } catch {
    return null;
  }
  return null;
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

function assetForQuestion(assets: ExamQuestionAsset[], question: ExamQuestion) {
  return assets.find(
    (asset) =>
      asset.module === question.module &&
      question.question_no >= asset.question_start &&
      question.question_no <= asset.question_end,
  );
}

function getChoiceItems(question: ExamQuestion): ChoiceItem[] {
  const answer = (question.answer || "").trim();
  const text = cleanExamText(question.question_text || "");
  const upperAnswer = answer.toUpperCase();
  const questionType = (question.question_type || "").toLowerCase();
  const choiceTask =
    ["matching", "map_labelling", "multiple_choice", "multi_select"].includes(questionType) ||
    /choose\s+(?:the correct|two|three|four|five|six)|correct letter/i.test(text);

  if (["TRUE", "FALSE", "NOT GIVEN"].includes(upperAnswer)) {
    return ["TRUE", "FALSE", "NOT GIVEN"].map((label) => ({ label, text: label }));
  }
  if (["YES", "NO", "NOT GIVEN"].includes(upperAnswer)) {
    return ["YES", "NO", "NOT GIVEN"].map((label) => ({ label, text: label }));
  }

  if (!choiceTask) {
    return [];
  }

  const optionMap = optionTextMap(text, question.question_no, questionType);
  if (optionMap.size >= 2) {
    return Array.from(optionMap.entries())
      .sort(([left], [right]) => left.localeCompare(right))
      .map(([label, optionText]) => ({ label, text: optionText }));
  }

  const expectedLetters = expectedChoiceLabels(text);
  if (expectedLetters.length >= 2) {
    return expectedLetters.map((label) => ({ label, text: label }));
  }

  const letters = Array.from(
    new Set(
      Array.from(text.matchAll(/(?:^|\n)\s*([A-J])[\)._\s-]/g))
        .map((match) => match[1])
        .filter(Boolean),
    ),
  );
  if (letters.length >= 2) {
    return letters.sort().map((label) => ({ label, text: label }));
  }

  const answerLetters = answer.match(/\b[A-J]\b/g);
  if (answerLetters?.length) {
    const highestAnswerLetter = answerLetters.sort().at(-1);
    const maxLetter = highestAnswerLetter || "C";
    return "ABCDEFGHIJ"
      .slice(0, "ABCDEFGHIJ".indexOf(maxLetter) + 1)
      .split("")
      .map((label) => ({ label, text: label }));
  }

  return [];
}

function expectedChoiceLabels(text: string) {
  const alphabet = "ABCDEFGHIJ";
  const patterns = [
    /\bA\s*[-–—]\s*([A-J])\b/i,
    /\bA\s*,\s*B\s*(?:,\s*)?(?:or|and)?\s*([C-J])\b/i,
    /letters?\s*,?\s*A\s*[-–—]\s*([A-J])\b/i,
    /correct letter\s*,?\s*A\s*[-–—]\s*([A-J])\b/i,
  ];

  for (const pattern of patterns) {
    const match = text.match(pattern);
    if (match?.[1]) {
      return alphabet.slice(0, alphabet.indexOf(match[1].toUpperCase()) + 1).split("");
    }
  }

  return [];
}

function optionTextMap(text: string, questionNo: number, questionType: string) {
  const groups = optionGroups(text, questionType === "multiple_choice");
  const range = questionRange(text);
  const groupIndex = range && questionNo >= range.start && questionNo <= range.end ? questionNo - range.start : -1;
  const selectedGroup = groupIndex >= 0 && groups[groupIndex] ? groups[groupIndex] : groups.length === 1 ? groups[0] : [];

  return new Map(selectedGroup.map((choice) => [choice.label, choice.text]));
}

function questionRange(text: string) {
  const match = text.match(/Questions?\s+(\d+)\s*(?:[-–—]|and)\s*(\d+)/i);
  if (!match) return null;
  return { start: Number(match[1]), end: Number(match[2]) };
}

function optionGroups(text: string, allowGluedLabels: boolean) {
  const groups: ChoiceItem[][] = [];
  let current: ChoiceItem[] = [];
  const lines = text
    .replace(/([?.])\s+([A-J])\s+([A-Z0-9])/g, "$1\n$2 $3")
    .split(/\n+/)
    .map((line) => line.trim().replace(/^[\u2022\u25cf]\s+/, "E "))
    .filter(Boolean);

  for (const line of lines) {
    if (/^(choose|complete|correct|candidate|cambridge)\b/i.test(line)) continue;
    const match =
      line.match(/^([A-J])(?:\1|[\).]|\s|[-_=])+(.{1,140})$/i) ||
      (allowGluedLabels ? line.match(/^([A-J])([a-z0-9].{0,140})$/) : null);
    if (!match) continue;
    const label = match[1].toUpperCase();
    const optionText = match[2].trim().replace(/^[-_=]+\s*/, "").replace(/[.;,]\s*$/, "");
    const previousLabel = current.at(-1)?.label;
    if (previousLabel && "ABCDEFGHIJ".indexOf(label) <= "ABCDEFGHIJ".indexOf(previousLabel)) {
      groups.push(current);
      current = [];
    }

    if (
      optionText &&
      !/^questions?\b/i.test(optionText) &&
      !/^[-_=]+$/.test(optionText)
    ) {
      current.push({ label, text: optionText });
    }
  }

  if (current.length) {
    groups.push(current);
  }

  return groups.filter((group) => group.length >= 2);
}

function cleanExamText(text: string) {
  return text
    .replace(/om™moow\s*p>/gi, "")
    .replace(/moow\s*>/gi, "")
    .replace(/moowp?>/gi, "")
    .replace(/mwe[^\w\s]{0,6}/gi, "")
    .replace(/皞|怱/g, "")
    .replace(/\bC_\s+/g, "C ")
    .replace(/\bH_\s+/g, "H ")
    .replace(/[ \t]+\n/g, "\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function passageNoForQuestion(question: ExamQuestion) {
  const marker = `${question.part_or_passage || ""} ${question.instruction || ""}`.match(
    /passage\s*([1-3])/i,
  );
  if (marker) return Number(marker[1]);
  if (question.question_no <= 13) return 1;
  if (question.question_no <= 26) return 2;
  return 3;
}

function isMultiAnswer(question: ExamQuestion) {
  const text = `${question.question_text} ${question.instruction || ""}`.toLowerCase();
  const answer = (question.answer || "").toLowerCase();
  return answer.includes("in either order") || /\bchoose\s+(two|three|four)\b/.test(text);
}

const styles: Record<string, React.CSSProperties> = {
  toolbar: {
    display: "grid",
    gridTemplateColumns: "minmax(140px, 180px) 1fr auto",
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
  setInfo: {
    display: "grid",
    gap: 4,
    color: "#374151",
  },
  actions: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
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
    gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))",
    gap: 12,
    marginBottom: 16,
  },
  metric: {
    display: "grid",
    gap: 4,
    padding: 12,
    border: "1px solid #e5e7eb",
    borderRadius: 8,
    background: "#ffffff",
  },
  level: {
    color: "#111827",
    fontWeight: 700,
  },
  insight: {
    marginTop: 12,
  },
  planBox: {
    display: "grid",
    gap: 8,
    marginTop: 16,
    padding: 14,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#f9fafb",
  },
  questionList: {
    display: "grid",
    gap: 16,
  },
  readingShell: {
    display: "grid",
    gridTemplateColumns: "minmax(320px, 0.95fr) minmax(360px, 1.05fr)",
    gap: 18,
    alignItems: "start",
  },
  passagePanel: {
    position: "sticky",
    top: 84,
    display: "grid",
    gridTemplateRows: "auto minmax(0, 1fr)",
    gap: 12,
    height: "calc(100vh - 110px)",
    maxHeight: "calc(100vh - 110px)",
    padding: 18,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    overflow: "hidden",
  },
  passageTabs: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
  },
  passageTab: {
    padding: "8px 10px",
    borderRadius: 8,
    border: "1px solid #d1d5db",
    fontWeight: 700,
    cursor: "pointer",
  },
  passageArticle: {
    overflowY: "auto",
    minHeight: 0,
    maxHeight: "100%",
    paddingRight: 6,
    lineHeight: 1.72,
  },
  passageTitle: {
    margin: "0 0 12px",
    fontSize: 22,
    color: "#111827",
  },
  passageText: {
    whiteSpace: "pre-wrap",
    color: "#1f2937",
    fontSize: 16,
  },
  passageEmpty: {
    padding: 12,
    borderRadius: 8,
    background: "#fef2f2",
    color: "#991b1b",
  },
  questionMeta: {
    display: "flex",
    gap: 8,
    flexWrap: "wrap",
    color: "#6b7280",
    fontSize: 13,
    marginBottom: 10,
  },
  inlineLink: {
    padding: 0,
    border: 0,
    background: "transparent",
    color: "#1d4ed8",
    fontWeight: 700,
    cursor: "pointer",
  },
  questionText: {
    whiteSpace: "pre-wrap",
    fontFamily: "inherit",
    lineHeight: 1.55,
    background: "#f9fafb",
    border: "1px solid #e5e7eb",
    borderRadius: 8,
    padding: 12,
    overflowX: "auto",
  },
  assetFrame: {
    margin: "12px 0",
    padding: 10,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    overflowX: "auto",
  },
  assetImage: {
    display: "block",
    width: "100%",
    maxWidth: 760,
    height: "auto",
    margin: "0 auto",
  },
  choiceGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
    gap: 8,
  },
  choiceButton: {
    padding: "10px 12px",
    borderRadius: 8,
    border: "1px solid #d1d5db",
    color: "#111827",
    fontWeight: 700,
    cursor: "pointer",
    textAlign: "left",
  },
  optionBank: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
    gap: 8,
    margin: "0 0 12px",
    padding: 12,
    borderRadius: 8,
    background: "#f3f4f6",
  },
  optionBankItem: {
    display: "grid",
    gridTemplateColumns: "24px 1fr",
    gap: 6,
    color: "#111827",
  },
  correctBox: {
    display: "grid",
    gap: 4,
    marginTop: 12,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #bbf7d0",
    background: "#f0fdf4",
    color: "#166534",
  },
  wrongBox: {
    display: "grid",
    gap: 4,
    marginTop: 12,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #fecaca",
    background: "#fef2f2",
    color: "#991b1b",
  },
  unscoredBox: {
    display: "grid",
    gap: 4,
    marginTop: 12,
    padding: 12,
    borderRadius: 8,
    border: "1px solid #fde68a",
    background: "#fffbeb",
    color: "#92400e",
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
