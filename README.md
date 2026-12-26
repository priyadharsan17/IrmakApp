# Turkish English Exam Practice

A desktop practice app built with Python, PySide6, QML, JSON question banks and SQLite persistence.

## Features

- Subjects and categories loaded dynamically from `data/catalog.json`
- Separate JSON question bank for each category
- Practice and exam modes with one question per screen
- 120-minute exam timer with automatic submission at time expiry
- Exam scoring deducts one mark for every four incorrect answers; unanswered questions are not penalised
- Dashboard tiles for practice and exam summaries, with a filterable score history
- Subject statistics with a radar chart and separate practice/exam filters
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

## Build a standalone Windows executable

Run the PowerShell build script from the project folder. It installs PyInstaller into the project virtual environment and creates a one-file, windowed executable with the PySide6/Qt libraries, QML files, question catalog, question banks, and book icon bundled inside:

```powershell
./tools/build_windows.ps1
```

The build reads `version.json` and writes a versioned executable such as `dist/IrmakApp-1.1.0.exe`. Change its `major`, `minor`, or `patch` values before a release. The app keeps notes and score history in `C:\IrmakApp\UserData`, outside the executable, so rebuilding or replacing the app does not overwrite that data. Add `-Clean` to ask PyInstaller for a clean rebuild.

Unsigned builds can be blocked by Windows Smart App Control on another PC. For distribution, use a code-signing certificate trusted by Windows and available in the Current User or Local Machine personal certificate store, then build with its thumbprint:

```powershell
./tools/build_windows.ps1 -CertificateThumbprint "YOUR_CERTIFICATE_THUMBPRINT"
```

The script uses SignTool from the Windows SDK and timestamps the signature. A self-signed certificate is not trusted by Smart App Control on your friend's PC.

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

## Persistent user data

At startup, the app copies the bundled catalog and question files to `C:\IrmakApp\UserData\data` and reads them from there. New bundled files and category/activity IDs are added automatically when the app is updated. Bundled files replace their user-data copies only when those copies still match the last bundled version; user-edited files and user-added catalog entries are kept.

Notes, attempts, and answer summaries are stored in `C:\IrmakApp\UserData\exam_data.db`, outside the app folder, so updates do not replace them. On first launch, an existing `database/exam_data.db` is copied there if the persistent database does not already exist. Set `IRMAKAPP_USER_DATA_DIR` to use a different location.

Exam attempts record the net score and time used along with the correct, incorrect, and unanswered counts. Practice-mode results do not use negative marking or a timer.

## Current practice content

The catalog currently shows English with one category: **Full Practice Exams**. It contains 10 YDT tests with 80 questions each. The question text, options, and passages are stored in `data/questions/english/exams/`; stable question IDs and the existing answer keys are preserved. The workbook used to correct the question content did not include answer keys.

The notes screen groups saved notes by subject, category, practice test, and question. Expand or collapse each level to browse, and open a note to return to its question.
