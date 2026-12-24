import json
import re
import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer
from backend.category_manager import CategoryManager


class ExamManager(QObject):
    changed = Signal()
    pageChanged = Signal()
    noteChanged = Signal()

    def __init__(self, base_dir: Path, user_data_dir: Path | None = None):
        super().__init__()
        self.base_dir = Path(base_dir).resolve()
        self.user_data_dir = Path(user_data_dir).resolve() if user_data_dir else None
        self.data_dir = self.user_data_dir / "data" if self.user_data_dir else self.base_dir / "data"
        self.questions_dir = self.data_dir / "questions"
        self.catalog = CategoryManager(self.data_dir)
        self.db_path = (self.user_data_dir / "exam_data.db" if self.user_data_dir
                        else self.base_dir / "database" / "exam_data.db")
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
        self._notes_source = []
        self._expanded_note_groups = set()
        self._scores = []
        self._scores_source = []
        self._expanded_score_groups = set()
        self._note_question_index = self._build_note_question_index()
        self._score_test_index = self._build_score_test_index()
        self._selected_subject = ""
        self._selected_category = ""
        self._selected_activity = ""
        self._time_limit_seconds = 120 * 60
        self._remaining_seconds = 0
        self._exam_timer = QTimer(self)
        self._exam_timer.setInterval(1000)
        self._exam_timer.timeout.connect(self._tick_exam_timer)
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
            attempt_columns = {row[1] for row in con.execute("PRAGMA table_info(attempts)")}
            if "score" not in attempt_columns:
                con.execute("ALTER TABLE attempts ADD COLUMN score REAL NOT NULL DEFAULT 0")
                con.execute("""
                    UPDATE attempts
                    SET score = CASE WHEN mode = 'exam' THEN correct - (incorrect / 4.0) ELSE correct END
                """)
            if "duration_seconds" not in attempt_columns:
                con.execute("ALTER TABLE attempts ADD COLUMN duration_seconds INTEGER NOT NULL DEFAULT 0")
            con.execute("""
                UPDATE attempts
                SET score = CASE WHEN mode = 'exam' THEN correct - (incorrect / 4.0) ELSE correct END
                WHERE score = 0 AND duration_seconds = 0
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
            bank_path = (self.data_dir / bank_name).resolve()
            questions_root = (self.data_dir / "questions").resolve()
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

    @Property("QVariantList", notify=changed)
    def scores(self):
        return self._scores

    @Property(int, notify=changed)
    def scoreCount(self):
        return len(self._scores_source)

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

    @Property(str, notify=changed)
    def timeRemainingText(self):
        hours, remaining = divmod(self._remaining_seconds, 3600)
        minutes, seconds = divmod(remaining, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    @Slot(str)
    def setMode(self, mode):
        if mode not in ("practice", "exam"):
            return
        if mode != self._mode:
            self._exam_timer.stop()
            self._remaining_seconds = 0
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
        self._exam_timer.stop()
        self._remaining_seconds = self._time_limit_seconds if self._mode == "exam" else 0
        self._refresh_note()
        self._page = "exam"
        if self._mode == "exam":
            self._exam_timer.start()
        self.pageChanged.emit()
        self.changed.emit()
        self.noteChanged.emit()

    def _tick_exam_timer(self):
        if self._mode != "exam" or self._submitted:
            self._exam_timer.stop()
            return
        self._remaining_seconds = max(0, self._remaining_seconds - 1)
        if self._remaining_seconds == 0:
            self.submitTest()
        else:
            self.changed.emit()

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

    def _build_note_question_index(self):
        index = {}
        for subject in self.catalog.subjects:
            for category in subject["categories"]:
                for activity in category["activities"]:
                    try:
                        path = Path(activity["path"])
                        data = json.loads(path.read_text(encoding="utf-8"))
                        items = data.get("questions", [])
                        if "question_ids" in data:
                            bank_path = (self.data_dir / str(data.get("question_bank", ""))).resolve()
                            questions_root = (self.data_dir / "questions").resolve()
                            if not bank_path.is_relative_to(questions_root) or not bank_path.is_file():
                                continue
                            bank = json.loads(bank_path.read_text(encoding="utf-8"))
                            bank_items = bank.get("questions", [])
                            by_id = {}
                            if not isinstance(bank_items, list):
                                bank_items = []
                            for bank_item in bank_items:
                                if not isinstance(bank_item, dict):
                                    continue
                                if bank_item.get("type") == "passage":
                                    for sub in bank_item.get("sub_questions", []):
                                        if isinstance(sub, dict):
                                            by_id[str(sub.get("id", ""))] = sub
                                else:
                                    by_id[str(bank_item.get("id", ""))] = bank_item
                            requested_ids = data.get("question_ids", [])
                            items = [by_id[str(qid)] for qid in requested_ids
                                     if str(qid) in by_id] if isinstance(requested_ids, list) else []
                    except (OSError, json.JSONDecodeError, TypeError, ValueError):
                        continue

                    if not isinstance(items, list):
                        continue
                    question_number = 0
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        sub_questions = item.get("sub_questions", []) if item.get("type") == "passage" else [item]
                        if not isinstance(sub_questions, list):
                            continue
                        for question in sub_questions:
                            if not isinstance(question, dict):
                                continue
                            question_number += 1
                            question_id = str(question.get("id", ""))
                            if not question_id:
                                continue
                            number = question.get("source_question")
                            if not isinstance(number, int):
                                match = re.search(r"_q(\d+)$", question_id, re.I)
                                number = int(match.group(1)) if match else question_number
                            index[question_id] = {
                                "subject_id": subject["id"],
                                "subject_name": subject["name"],
                                "category_id": category["id"],
                                "category_name": category["name"],
                                "activity_id": activity["id"],
                                "activity_name": activity["name"],
                                "question_number": number,
                            }
        return index

    def _build_score_test_index(self):
        index = {}
        for subject in self.catalog.subjects:
            for category in subject["categories"]:
                for activity in category["activities"]:
                    test_id = f"{subject['id']}_{category['id']}_{activity['id']}"
                    index[test_id] = {
                        "subject_id": subject["id"],
                        "subject_name": subject["name"],
                        "category_id": category["id"],
                        "category_name": category["name"],
                        "activity_id": activity["id"],
                        "activity_name": activity["name"],
                    }
        return index

    def _refresh_notes(self):
        with self._connect() as con:
            rows = con.execute("""
                SELECT question_id, question_text, note_text, updated_at
                FROM notes ORDER BY updated_at DESC
            """).fetchall()
        self._notes_source = []
        for row in rows:
            question_id = row[0]
            metadata = self._note_question_index.get(question_id, {})
            self._notes_source.append({
                "question_id": question_id,
                "question": row[1],
                "note": row[2],
                "updated_at": row[3],
                "subject_id": metadata.get("subject_id", "other"),
                "subject_name": metadata.get("subject_name", "Other notes"),
                "category_id": metadata.get("category_id", "unfiled"),
                "category_name": metadata.get("category_name", "Unfiled"),
                "activity_id": metadata.get("activity_id", "unfiled"),
                "activity_name": metadata.get("activity_name", "Other questions"),
                "question_number": metadata.get("question_number", 0),
            })
        self._expanded_note_groups = set()
        for note in self._notes_source:
            self._expanded_note_groups.update({
                f"subject:{note['subject_id']}",
                f"category:{note['subject_id']}:{note['category_id']}",
                f"activity:{note['subject_id']}:{note['category_id']}:{note['activity_id']}",
            })
        self._rebuild_notes_tree()

    def _rebuild_notes_tree(self):
        roots = {}
        for note in self._notes_source:
            subject_id = note["subject_id"]
            category_id = note["category_id"]
            activity_id = note["activity_id"]
            subject_key = f"subject:{subject_id}"
            category_key = f"category:{subject_id}:{category_id}"
            activity_key = f"activity:{subject_id}:{category_id}:{activity_id}"
            subject = roots.setdefault(subject_key, {
                "key": subject_key, "title": note["subject_name"], "categories": {}, "count": 0,
            })
            category = subject["categories"].setdefault(category_key, {
                "key": category_key, "title": note["category_name"], "activities": {}, "count": 0,
            })
            activity = category["activities"].setdefault(activity_key, {
                "key": activity_key, "title": note["activity_name"], "notes": [], "count": 0,
            })
            activity["notes"].append(note)
            activity["count"] += 1
            category["count"] += 1
            subject["count"] += 1

        visible = []
        for subject in roots.values():
            visible.append({"kind": "group", "key": subject["key"], "title": subject["title"],
                            "level": 0, "count": subject["count"],
                            "expanded": subject["key"] in self._expanded_note_groups})
            if subject["key"] not in self._expanded_note_groups:
                continue
            for category in subject["categories"].values():
                visible.append({"kind": "group", "key": category["key"], "title": category["title"],
                                "level": 1, "count": category["count"],
                                "expanded": category["key"] in self._expanded_note_groups})
                if category["key"] not in self._expanded_note_groups:
                    continue
                for activity in category["activities"].values():
                    visible.append({"kind": "group", "key": activity["key"],
                                    "title": activity["title"], "level": 2,
                                    "count": activity["count"],
                                    "expanded": activity["key"] in self._expanded_note_groups})
                    if activity["key"] not in self._expanded_note_groups:
                        continue
                    ordered_notes = sorted(
                        activity["notes"],
                        key=lambda note: (note["question_number"] or 100000, note["updated_at"]),
                    )
                    for note in ordered_notes:
                        number = note["question_number"]
                        visible.append({**note, "kind": "note", "level": 3,
                                        "title": f"Question {number:03d}" if number else "Question"})
        self._notes = visible

    @Slot(str)
    def toggleNoteGroup(self, group_key):
        if group_key in self._expanded_note_groups:
            self._expanded_note_groups.remove(group_key)
        else:
            self._expanded_note_groups.add(group_key)
        self._rebuild_notes_tree()
        self.changed.emit()

    @Slot()
    def openScores(self):
        self._refresh_scores()
        self._page = "scores"
        self.pageChanged.emit()
        self.changed.emit()

    @Slot()
    def refreshScores(self):
        self._refresh_scores()
        self.changed.emit()

    def _refresh_scores(self):
        with self._connect() as con:
            rows = con.execute("""
                SELECT id, test_id, test_title, mode, total, correct, incorrect, unanswered,
                       created_at, score, duration_seconds
                FROM attempts ORDER BY created_at DESC, id DESC
            """).fetchall()
        self._scores_source = []
        for row in rows:
            attempt_id, test_id, title, mode, total, correct, incorrect, unanswered, created, score, duration = row
            mode = mode if mode in ("practice", "exam") else "practice"
            metadata = self._score_test_index.get(test_id, {})
            if score is None:
                score = correct - (incorrect / 4 if mode == "exam" else 0)
            score_text = f"Net score {score:.2f} / {total}" if mode == "exam" else f"Score {correct} / {total}"
            duration = max(0, int(duration or 0))
            hours, remainder = divmod(duration, 3600)
            minutes, seconds = divmod(remainder, 60)
            self._scores_source.append({
                "attempt_id": attempt_id,
                "test_id": test_id,
                "test_title": title,
                "mode": mode,
                "total": total,
                "correct": correct,
                "incorrect": incorrect,
                "unanswered": unanswered,
                "created_at": created,
                "score": score,
                "score_text": score_text,
                "summary_text": f"{correct} correct | {incorrect} incorrect | {unanswered} unanswered",
                "duration_text": (f"{hours:02d}:{minutes:02d}:{seconds:02d}" if duration else "Not recorded")
                                 if mode == "exam" else "",
                "subject_id": metadata.get("subject_id", "other"),
                "subject_name": metadata.get("subject_name", "Other"),
                "category_id": metadata.get("category_id", "unfiled"),
                "category_name": metadata.get("category_name", "Unfiled"),
                "activity_id": metadata.get("activity_id", test_id),
                "activity_name": metadata.get("activity_name", title),
            })
        self._expanded_score_groups = set()
        for attempt in self._scores_source:
            mode = attempt["mode"]
            subject_id = attempt["subject_id"]
            category_id = attempt["category_id"]
            activity_id = attempt["activity_id"]
            self._expanded_score_groups.update({
                f"score-mode:{mode}",
                f"score-subject:{mode}:{subject_id}",
                f"score-category:{mode}:{subject_id}:{category_id}",
                f"score-activity:{mode}:{subject_id}:{category_id}:{activity_id}",
            })
        self._rebuild_scores_tree()

    def _rebuild_scores_tree(self):
        roots = {
            mode: {"mode": mode, "title": "Practice scores" if mode == "practice" else "Exam scores",
                   "subjects": {}, "count": 0}
            for mode in ("practice", "exam")
        }
        for attempt in self._scores_source:
            mode = attempt["mode"]
            subject_id = attempt["subject_id"]
            category_id = attempt["category_id"]
            activity_id = attempt["activity_id"]
            root = roots[mode]
            subject_key = f"score-subject:{mode}:{subject_id}"
            category_key = f"score-category:{mode}:{subject_id}:{category_id}"
            activity_key = f"score-activity:{mode}:{subject_id}:{category_id}:{activity_id}"
            subject = root["subjects"].setdefault(subject_key, {
                "key": subject_key, "title": attempt["subject_name"], "categories": {}, "count": 0,
            })
            category = subject["categories"].setdefault(category_key, {
                "key": category_key, "title": attempt["category_name"], "activities": {}, "count": 0,
            })
            activity = category["activities"].setdefault(activity_key, {
                "key": activity_key, "title": attempt["activity_name"], "attempts": [], "count": 0,
            })
            activity["attempts"].append(attempt)
            activity["count"] += 1
            category["count"] += 1
            subject["count"] += 1
            root["count"] += 1

        visible = []
        for mode, root in roots.items():
            root_key = f"score-mode:{mode}"
            visible.append({"kind": "group", "key": root_key, "title": root["title"],
                            "level": 0, "count": root["count"],
                            "expanded": root_key in self._expanded_score_groups})
            if root_key not in self._expanded_score_groups:
                continue
            for subject in root["subjects"].values():
                visible.append({"kind": "group", "key": subject["key"], "title": subject["title"],
                                "level": 1, "count": subject["count"],
                                "expanded": subject["key"] in self._expanded_score_groups})
                if subject["key"] not in self._expanded_score_groups:
                    continue
                for category in subject["categories"].values():
                    visible.append({"kind": "group", "key": category["key"], "title": category["title"],
                                    "level": 2, "count": category["count"],
                                    "expanded": category["key"] in self._expanded_score_groups})
                    if category["key"] not in self._expanded_score_groups:
                        continue
                    for activity in category["activities"].values():
                        visible.append({"kind": "group", "key": activity["key"],
                                        "title": activity["title"], "level": 3,
                                        "count": activity["count"],
                                        "expanded": activity["key"] in self._expanded_score_groups})
                        if activity["key"] not in self._expanded_score_groups:
                            continue
                        for attempt in activity["attempts"]:
                            visible.append({**attempt, "kind": "score", "level": 4,
                                            "title": attempt["created_at"]})
        self._scores = visible

    @Slot(str)
    def toggleScoreGroup(self, group_key):
        if group_key in self._expanded_score_groups:
            self._expanded_score_groups.remove(group_key)
        else:
            self._expanded_score_groups.add(group_key)
        self._rebuild_scores_tree()
        self.changed.emit()

    @Slot(str)
    def openNoteQuestion(self, question_id):
        metadata = self._note_question_index.get(question_id)
        if metadata and (
            self._selected_subject != metadata["subject_id"]
            or self._selected_category != metadata["category_id"]
            or self._selected_activity != metadata["activity_id"]
        ):
            self._select_activity(metadata["subject_id"], metadata["category_id"], metadata["activity_id"])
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
        remaining_seconds = self._remaining_seconds if self._mode == "exam" else 0
        duration_seconds = self._time_limit_seconds - remaining_seconds if self._mode == "exam" else 0
        self._exam_timer.stop()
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
        negative_marking = self._mode == "exam"
        score = correct - (incorrect / 4 if negative_marking else 0)
        with self._connect() as con:
            cur = con.execute("""
                INSERT INTO attempts(test_id, test_title, mode, total, correct, incorrect, unanswered,
                                     score, duration_seconds)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (self._test_id, self._test_title, self._mode, total, correct, incorrect,
                  unanswered, score, duration_seconds))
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
            "score": f"{score:.2f}" if negative_marking else str(correct),
            "negative_marking": negative_marking,
            "time_used_seconds": duration_seconds,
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
        self._exam_timer.stop()
        self._remaining_seconds = 0
        self._refresh_note()
        self._page = "exam"
        self.pageChanged.emit()
        self.changed.emit()
        self.noteChanged.emit()

    @Slot()
    def backHome(self):
        self._exam_timer.stop()
        self._remaining_seconds = 0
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
