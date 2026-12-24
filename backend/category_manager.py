"""Validated access to the subject and category catalog."""

import json
from pathlib import Path


class CategoryManager:
    def __init__(self, base_dir: Path):
        self.base_dir = Path(base_dir).resolve()
        self.catalog_path = self.base_dir / "data" / "catalog.json"
        self.errors = []
        self.subjects = []
        self._load()

    def _load(self):
        try:
            data = json.loads(self.catalog_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("catalog root must be an object")
            raw_subjects = data.get("subjects", [])
            if not isinstance(raw_subjects, list):
                raise ValueError("'subjects' must be a list")
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.errors.append(f"Catalog could not be loaded: {exc}")
            return

        used_subjects = set()
        for raw in raw_subjects:
            if not isinstance(raw, dict):
                continue
            sid = str(raw.get("id", ""))
            if not sid or sid in used_subjects:
                self.errors.append(f"Skipped subject with missing or duplicate id: {sid!r}")
                continue
            used_subjects.add(sid)
            subject = {"id": sid, "name": str(raw.get("name", sid)),
                       "description": str(raw.get("description", "")), "categories": []}
            used_categories = set()
            for category in raw.get("categories", []):
                if not isinstance(category, dict):
                    continue
                cid = str(category.get("id", ""))
                if not cid or cid in used_categories:
                    self.errors.append(f"Skipped invalid category in {sid}")
                    continue
                raw_activities = category.get("activities")
                if raw_activities is None:
                    raw_activities = [{"id": cid, "name": category.get("name", cid),
                                       "file": category.get("file", "")}]
                activities = []
                used_activities = set()
                for activity in (raw_activities if isinstance(raw_activities, list) else []):
                    if not isinstance(activity, dict):
                        continue
                    aid, filename = str(activity.get("id", "")), str(activity.get("file", ""))
                    if not aid or aid in used_activities or not filename:
                        self.errors.append(f"Skipped invalid activity in {sid}/{cid}")
                        continue
                    path = (self.base_dir / "data" / filename).resolve()
                    questions_root = (self.base_dir / "data" / "questions").resolve()
                    if not path.is_relative_to(questions_root) or path.suffix.lower() != ".json":
                        self.errors.append(f"Skipped unsafe question file for {sid}/{cid}/{aid}")
                        continue
                    used_activities.add(aid)
                    activities.append({"id": aid, "name": str(activity.get("name", aid)),
                                       "kind": str(activity.get("kind", "practice")),
                                       "expected_questions": activity.get("expected_questions"),
                                       "path": str(path), "file": filename})
                used_categories.add(cid)
                subject["categories"].append({"id": cid, "name": str(category.get("name", cid)),
                                              "activities": activities})
            self.subjects.append(subject)

    def categories_for(self, subject_id):
        subject = next((s for s in self.subjects if s["id"] == subject_id), None)
        return subject["categories"][:] if subject else []

    def find_category(self, subject_id, category_id):
        return next((c for c in self.categories_for(subject_id) if c["id"] == category_id), None)

    def activities_for(self, subject_id, category_id):
        category = self.find_category(subject_id, category_id)
        return category["activities"][:] if category else []

    def find_activity(self, subject_id, category_id, activity_id):
        return next((a for a in self.activities_for(subject_id, category_id)
                     if a["id"] == activity_id), None)
