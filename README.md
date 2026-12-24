# Turkish English Exam Practice

A desktop practice app built with Python, PySide6, QML, JSON question banks and SQLite persistence.

## Features

- Subjects and categories loaded dynamically from `data/catalog.json`
- Separate JSON question bank for each category
- Practice and exam modes with one question per screen
- Shared passages with multiple associated questions
- Per-question notes saved automatically to SQLite
- Results summary, answer review and incorrect-question retests

## Setup and run

Python 3.10+ is recommended.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Add a subject or category

Edit `data/catalog.json`. Categories contain selectable activities. Each activity points to a JSON file under `data/questions/`; legacy categories with a `file` field are still accepted as a single activity:

```json
{
  "id": "practice_exams",
  "name": "Full Practice Exams",
  "activities": [
    {
      "id": "ydt_test_01",
      "name": "YDT Practice Test 1",
      "kind": "exam",
      "file": "questions/english/exams/test_01.json",
      "expected_questions": 80
    }
  ]
}
```

A question file contains `category_name` or `title`, and either a `questions` array or an ordered `question_ids` list with a `question_bank` path. The latter lets a full exam reuse questions from a reviewed bank while preserving test order. `expected_questions` is checked when the activity loads.

Give every question a stable ID unique across imported books and banks. Prefix imported IDs with a source/test namespace (for example `ogm_grammar_2026_pronouns_q001`) so notes and attempt history cannot collide. Each question has `question`, `options`, `correct_answer`, and optional `explanation`. Options are an object keyed by answer labels; five choices are supported. The loader also accepts the starter format with an options array and a zero-based integer `answer`.

For traceability, imported questions should include source metadata such as `source_id`, `source_page`, printed test/question labels, and a `review_status`. Keep extracted content as a draft until question text, option ordering, and answer-key matching have been checked. This is especially important for PDFs where text extraction can reorder columns or misread fonts.

Passage questions use a parent item with `type: "passage"`, `group_id`, `passage`, and a `sub_questions` array. Each sub-question has its own stable ID and the same question fields as a standalone item. Activity sets can select passage sub-question IDs from a question bank.

Malformed or missing catalog/question files are surfaced in the selected activity title; unavailable sets remain visible in the picker. Catalog question paths are constrained to JSON files inside `data/questions/`.

## Persistence

The app creates `database/exam_data.db` automatically. Notes are keyed by stable question ID. Attempts and answer summaries are stored in SQLite with a subject/category/activity test ID.

## Current practice content

The catalog currently shows English with one category: **Full Practice Exams**. It contains 10 YDT tests with 80 questions each. The question text, options, and passages are stored in `data/questions/english/exams/`; stable question IDs and the existing answer keys are preserved. The workbook used to correct the question content did not include answer keys.

The app creates the SQLite database locally at `database/exam_data.db`. Do not commit that file; it stores notes and attempt history for the local user.
