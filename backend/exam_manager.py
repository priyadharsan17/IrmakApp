import json
import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot
from backend.category_manager import CategoryManager


class ExamManager(QObject):
    changed = Signal()
    pageChanged = Signal()
    noteChanged = Signal()

    def __init__(self, base_dir: Path):
        super().__init__()
        self.base_dir = base_dir
        self.questions_dir = base_dir / "data" / "questions"
        self.catalog = CategoryManager(base_dir)
        self.db_path = base_dir / "database" / "exam_data.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self._page = "dashboard"
        self._mode = "practice"
        self._test_title = "English Practice"
        self._questions = []
        self._active_indices = []
        self._index = 0
        self._answers = {}
        self._submitted = False
        self._results = {}
        self._note_text = ""
        self._notes = []
        self._selected_subject = ""
        self._selected_category = ""
        self._selected_activity = ""
        self._init_db()
        for subject in self.catalog.subjects:
            for category in subject["categories"]:
                for activity in category["activities"]:
                    self._select_activity(subject["id"], category["id"], activity["id"])
                    if self._questions:
                        break
                if self._questions:
                    break
            if self._questions:
                break

    def _connect(self):
        con = sqlite3.connect(self.db_path)
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def _init_db(self):
        with self._connect() as con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS notes (
                    question_id TEXT PRIMARY KEY,
                    question_text TEXT NOT NULL,
                    note_text TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            con.execute("""
                CREATE TABLE IF NOT EXISTS attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_id TEXT NOT NULL,
                    test_title TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    total INTEGER NOT NULL,
                    correct INTEGER NOT NULL,
                    incorrect INTEGER NOT NULL,
                    unanswered INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            con.execute("""
                CREATE TABLE IF NOT EXISTS attempt_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempt_id INTEGER NOT NULL,
                    question_id TEXT NOT NULL,
                    selected_answer TEXT,
                    correct_answer TEXT NOT NULL,
                    is_correct INTEGER NOT NULL,
                    FOREIGN KEY(attempt_id) REFERENCES attempts(id) ON DELETE CASCADE
                )
            """)

    @Property("QVariantList", notify=changed)
    def subjects(self):
        return [{"id": s["id"], "name": s["name"], "description": s["description"],
                 "category_count": len(s["categories"])} for s in self.catalog.subjects]

    @Property("QVariantList", notify=changed)
    def categories(self):
        return [{"id": c["id"], "name": c["name"]}
                for c in self.catalog.categories_for(self._selected_subject)]

    @Property("QVariantList", notify=changed)
    def activities(self):
        return [{"id": a["id"], "name": a["name"], "kind": a["kind"],
                 "expected_questions": a["expected_questions"], "available": Path(a["path"]).is_file()}
                for a in self.catalog.activities_for(self._selected_subject, self._selected_category)]

    @Property(str, notify=changed)
    def selectedSubject(self):
        return self._selected_subject

    @Property(str, notify=changed)
    def selectedCategory(self):
        return self._selected_category

    @Property(str, notify=changed)
    def selectedActivity(self):
        return self._selected_activity

    @Property(str, notify=changed)
    def activityKind(self):
        activity = self.catalog.find_activity(self._selected_subject, self._selected_category,
                                              self._selected_activity)
        return activity["kind"] if activity else "practice"

    @Slot(str)
    def selectSubject(self, subject_id):
        if not any(s["id"] == subject_id for s in self.catalog.subjects):
            return
        self._selected_subject = subject_id
        categories = self.catalog.categories_for(subject_id)
        self._selected_category = ""
        self._selected_activity = ""
        self._questions = []
        self._active_indices = []
        self._index = 0
        if categories:
            self._select_category(subject_id, categories[0]["id"])
        else:
            self.changed.emit()

    @Slot(str)
    def selectCategory(self, category_id):
        self._select_category(self._selected_subject, category_id)

    def _select_category(self, subject_id, category_id):
        category = self.catalog.find_category(subject_id, category_id)
        if not category:
            return
        self._selected_subject, self._selected_category = subject_id, category_id
        self._selected_activity = ""
        self._questions = []
        self._active_indices = []
        self._index = 0
        if category["activities"]:
            self._select_activity(subject_id, category_id, category["activities"][0]["id"])
        else:
            self._test_title = category["name"]
            self.changed.emit()

    @Slot(str)
    def selectActivity(self, activity_id):
        self._select_activity(self._selected_subject, self._selected_category, activity_id)

    def _select_activity(self, subject_id, category_id, activity_id):
        activity = self.catalog.find_activity(subject_id, category_id, activity_id)
        category = self.catalog.find_category(subject_id, category_id)
        if not activity or not category:
            return
        try:
            self._load_json(Path(activity["path"]))
            expected = activity.get("expected_questions")
            if expected is not None and len(self._questions) != expected:
                raise ValueError(f"expected {expected} questions, found {len(self._questions)}")
            self._selected_subject, self._selected_category = subject_id, category_id
            self._selected_activity = activity_id
            self._test_id = f"{subject_id}_{category_id}_{activity_id}"
            self._test_title = activity["name"]
            self.changed.emit()
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self._selected_subject, self._selected_category = subject_id, category_id
            self._selected_activity = activity_id
            self._questions = []
            self._active_indices = []
            self._index = 0
            self._test_title = f"Could not load {activity['name']}"
            self.catalog.errors.append(f"{activity['file']}: {exc}")
            self.changed.emit()

    def _load_json(self, path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("question file root must be an object")
        self._test_id = data.get("category_id", data.get("test_id", path.stem))
        self._test_title = data.get("category_name", data.get("title", path.stem))
        self._questions = []
        items = data.get("questions", [])
        if "question_ids" in data:
            bank_name = str(data.get("question_bank", ""))
            bank_path = (self.base_dir / "data" / bank_name).resolve()
            questions_root = (self.base_dir / "data" / "questions").resolve()
            if not bank_name or not bank_path.is_relative_to(questions_root) or bank_path.suffix.lower() != ".json":
                raise ValueError("question_bank must point to a JSON file inside data/questions")
            bank_data = json.loads(bank_path.read_text(encoding="utf-8"))
            if not isinstance(bank_data, dict) or not isinstance(bank_data.get("questions", []), list):
                raise ValueError("question bank must contain a questions list")
            bank_questions = {}
            for bank_item in bank_data.get("questions", []):
                if not isinstance(bank_item, dict):
                    continue
                if bank_item.get("type") == "passage":
                    sub_questions = bank_item.get("sub_questions", [])
                    if not isinstance(sub_questions, list):
                        continue
                    for sub in sub_questions:
                        if not isinstance(sub, dict):
                            continue
                        q = dict(sub)
                        q["passage"] = bank_item.get("passage", "")
                        q["group_id"] = bank_item.get("group_id", "")
                        q["type"] = "single"
                        bank_questions[str(q.get("id", ""))] = q
                else:
                    q = dict(bank_item)
                    bank_questions[str(q.get("id", ""))] = q
            requested_ids = data.get("question_ids", [])
            if not isinstance(requested_ids, list):
                raise ValueError("question_ids must be a list")
            missing = [str(qid) for qid in requested_ids if str(qid) not in bank_questions]
            if missing:
                raise ValueError(f"question set references missing IDs: {', '.join(missing[:5])}")
            items = [dict(bank_questions[str(qid)]) for qid in requested_ids]
        if not isinstance(items, list):
            raise ValueError("questions must be a list")
        seen_ids = set()
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get("type") == "passage":
                passage = item.get("passage", "")
                for sub in item.get("sub_questions", []):
                    q = dict(sub)
                    q["passage"] = passage
                    q["group_id"] = item.get("group_id", "")
                    q["question_type"] = "passage"
                    self._questions.append(q)
            else:
                q = dict(item)
                # Accept either keyed options/correct_answer or legacy indexed options/answer.
                if isinstance(q.get("options"), list):
                    q["options"] = {chr(65 + i): value for i, value in enumerate(q["options"])}
                if "correct_answer" not in q and isinstance(q.get("answer"), int):
                    q["correct_answer"] = chr(65 + q["answer"])
                q["passage"] = item.get("passage", "")
                q["question_type"] = "single"
                self._questions.append(q)
        for q in self._questions:
            if isinstance(q.get("options"), list):
                q["options"] = {chr(65 + i): value for i, value in enumerate(q["options"])}
            if "correct_answer" not in q and isinstance(q.get("answer"), int):
                q["correct_answer"] = chr(65 + q["answer"])
            qid = str(q.get("id", ""))
            options = q.get("options", {})
            if not qid or qid in seen_ids:
                raise ValueError("every question must have a unique stable id within its bank")
            if not isinstance(options, dict) or not options:
                raise ValueError(f"question {qid} must have an options object")
            if q.get("correct_answer") not in options:
                raise ValueError(f"question {qid} has an invalid correct_answer")
            seen_ids.add(qid)
        self._active_indices = list(range(len(self._questions)))
        self._index = 0
        self._answers = {}
        self._submitted = False

    def _current(self):
        if not self._active_indices:
            return {}
        source_index = self._active_indices[self._index]
        q = self._questions[source_index]
        return {
            "id": str(q.get("id", f"Q{source_index + 1}")),
            "question": q.get("question", ""),
            "passage": q.get("passage", ""),
            "options": q.get("options", {}),
            # Keep the answer key out of the QML question model during exams.
            "correct_answer": q.get("correct_answer", "") if self._mode == "practice" else "",
            "explanation": q.get("explanation", ""),
            "question_number": self._index + 1,
            "total": len(self._active_indices),
            "selected_answer": self._answers.get(str(q.get("id", f"Q{source_index + 1}")), ""),
            "show_result": self._mode == "practice" and bool(self._answers.get(str(q.get("id", f"Q{source_index + 1}")), "")),
            "is_correct": self._answers.get(str(q.get("id", f"Q{source_index + 1}")), "") == q.get("correct_answer", "")
        }

    def _refresh_note(self):
        q = self._current()
        self._note_text = ""
        if q:
            with self._connect() as con:
                row = con.execute("SELECT note_text FROM notes WHERE question_id = ?", (q["id"],)).fetchone()
            if row:
                self._note_text = row[0]

    @Property(str, notify=pageChanged)
    def page(self):
        return self._page

    @Property(str, notify=changed)
    def mode(self):
        return self._mode

    @Property(str, notify=changed)
    def testTitle(self):
        return self._test_title

    @Property("QVariantMap", notify=changed)
    def currentQuestion(self):
        return self._current()

    @Property(str, notify=noteChanged)
    def noteText(self):
        return self._note_text

    @Property("QVariantMap", notify=changed)
    def results(self):
        return self._results

    @Property("QVariantList", notify=changed)
    def notes(self):
        return self._notes

    @Property(int, notify=changed)
    def currentIndex(self):
        return self._index

    @Property(int, notify=changed)
    def totalQuestions(self):
        return len(self._active_indices)

    @Property(bool, notify=changed)
    def canGoPrevious(self):
        return self._index > 0

    @Property(bool, notify=changed)
    def canGoNext(self):
        return self._index < len(self._active_indices) - 1

    @Property(bool, notify=changed)
    def submitted(self):
        return self._submitted

    @Slot(str)
    def setMode(self, mode):
        if mode not in ("practice", "exam"):
            return
        self._mode = mode
        self.changed.emit()

    @Slot()
    def startTest(self):
        if not self._questions:
            return
        self._active_indices = list(range(len(self._questions)))
        self._index = 0
        self._answers = {}
        self._submitted = False
        self._results = {}
        self._refresh_note()
        self._page = "exam"
        self.pageChanged.emit()
        self.changed.emit()
        self.noteChanged.emit()

    @Slot(str)
    def chooseAnswer(self, answer):
        if self._submitted or not self._active_indices:
            return
        q = self._questions[self._active_indices[self._index]]
        qid = str(q.get("id"))
        self._answers[qid] = answer
        self.changed.emit()

    @Slot()
    def nextQuestion(self):
        if self._index < len(self._active_indices) - 1:
            self._index += 1
            self._refresh_note()
            self.changed.emit()
            self.noteChanged.emit()

    @Slot()
    def previousQuestion(self):
        if self._index > 0:
            self._index -= 1
            self._refresh_note()
            self.changed.emit()
            self.noteChanged.emit()

    @Slot(str)
    def saveNote(self, value):
        q = self._current()
        if not q:
            return
        self._note_text = value
        with self._connect() as con:
            if value.strip():
                con.execute("""
                    INSERT INTO notes(question_id, question_text, note_text, updated_at)
                    VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(question_id) DO UPDATE SET
                    question_text=excluded.question_text,
                    note_text=excluded.note_text,
                    updated_at=CURRENT_TIMESTAMP
                """, (q["id"], q["question"], value))
            else:
                con.execute("DELETE FROM notes WHERE question_id = ?", (q["id"],))
        self.noteChanged.emit()

    @Slot()
    def openNotes(self):
        self._refresh_notes()
        self._page = "notes"
        self.pageChanged.emit()
        self.changed.emit()

    def _refresh_notes(self):
        with self._connect() as con:
            rows = con.execute("""
                SELECT question_id, question_text, note_text, updated_at
                FROM notes ORDER BY updated_at DESC
            """).fetchall()
        self._notes = [
            {"question_id": r[0], "question": r[1], "note": r[2], "updated_at": r[3]}
            for r in rows
        ]

    @Slot(str)
    def openNoteQuestion(self, question_id):
        for idx, q in enumerate(self._questions):
            if str(q.get("id")) == question_id:
                self._active_indices = list(range(len(self._questions)))
                self._index = idx
                self._mode = "practice"
                self._submitted = False
                self._refresh_note()
                self._page = "exam"
                self.pageChanged.emit()
                self.changed.emit()
                self.noteChanged.emit()
                return

    @Slot()
    def submitTest(self):
        if self._submitted or not self._active_indices:
            return
        correct = incorrect = unanswered = 0
        answer_rows = []
        review = []
        for active_idx in self._active_indices:
            q = self._questions[active_idx]
            qid = str(q.get("id"))
            selected = self._answers.get(qid, "")
            right = q.get("correct_answer", "")
            is_correct = bool(selected) and selected == right
            if not selected:
                unanswered += 1
            elif is_correct:
                correct += 1
            else:
                incorrect += 1
            answer_rows.append((qid, selected or None, right, int(is_correct)))
            review.append({
                "id": qid,
                "question": q.get("question", ""),
                "selected": selected or "—",
                "correct": right,
                "is_correct": is_correct,
                "explanation": q.get("explanation", "")
            })
        total = len(self._active_indices)
        with self._connect() as con:
            cur = con.execute("""
                INSERT INTO attempts(test_id, test_title, mode, total, correct, incorrect, unanswered)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (self._test_id, self._test_title, self._mode, total, correct, incorrect, unanswered))
            attempt_id = cur.lastrowid
            con.executemany("""
                INSERT INTO attempt_answers(attempt_id, question_id, selected_answer,
                                            correct_answer, is_correct)
                VALUES (?, ?, ?, ?, ?)
            """, [(attempt_id, *r) for r in answer_rows])
        self._submitted = True
        self._results = {
            "total": total,
            "correct": correct,
            "incorrect": incorrect,
            "unanswered": unanswered,
            "accuracy": round((correct / total) * 100) if total else 0,
            "review": review
        }
        self._page = "results"
        self.pageChanged.emit()
        self.changed.emit()

    @Slot()
    def retestIncorrect(self):
        wrong_ids = {
            item["id"] for item in self._results.get("review", [])
            if item["selected"] != "—" and not item["is_correct"]
        }
        self._active_indices = [
            i for i, q in enumerate(self._questions) if str(q.get("id")) in wrong_ids
        ]
        if not self._active_indices:
            return
        self._answers = {}
        self._index = 0
        self._submitted = False
        self._mode = "practice"
        self._refresh_note()
        self._page = "exam"
        self.pageChanged.emit()
        self.changed.emit()
        self.noteChanged.emit()

    @Slot()
    def backHome(self):
        self._page = "dashboard"
        self.pageChanged.emit()
        self.changed.emit()

    @Slot()
    def refreshNotes(self):
        self._refresh_notes()
        self.changed.emit()

    @Slot()
    def showResults(self):
        self._page = "results"
        self.pageChanged.emit()
        self.changed.emit()
