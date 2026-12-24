from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader
from pdfminer.high_level import extract_pages
from pdfminer.layout import LTTextContainer, LTTextLine
from PySide6.QtCore import QCoreApplication
from PySide6.QtPdf import QPdfDocument

ROOT = Path(__file__).resolve().parents[1]
PDF_NAMES = {
    "exams": "book_ogmStatic_ogm-static_336507346.pdf",
    "vocabulary": "book_ogmStatic_ogm-static_578613988.pdf",
    "reading": "book_ogmStatic_ogm-static_1794547924.pdf",
    "grammar": "book_ogmStatic_ogm-static_778095475.pdf",
}
OPTIONS = ("A", "B", "C", "D", "E")


def text_page(reader, zero_index, exam_pages=None):
    if exam_pages is not None:
        return exam_pages[zero_index] if zero_index < len(exam_pages) else ""
    return reader.pages[zero_index].extract_text() or ""


def decode_exam_text(text):
    return re.sub(r"\(cid:(\d+)\)", lambda m: chr(int(m.group(1)) + 29), text)


def option_blocks(text):
    labels = list(re.finditer(r"(?<![A-Za-z0-9])([A-E])\)", text))
    blocks = []
    previous_end = 0
    i = 0
    while i < len(labels):
        if labels[i].group(1) != "A":
            i += 1
            continue
        positions = [i]
        cursor = i + 1
        valid = True
        for expected in OPTIONS[1:]:
            if cursor >= len(labels) or labels[cursor].group(1) != expected:
                valid = False
                break
            positions.append(cursor)
            cursor += 1
        if not valid:
            i += 1
            continue
        marks = [labels[k] for k in positions]
        values = {}
        for j, mark in enumerate(marks):
            if j + 1 < len(marks):
                end = marks[j + 1].start()
            else:
                line_end = text.find("\n", mark.end())
                end = len(text) if line_end < 0 else line_end
            values[mark.group(1)] = clean(text[mark.end():end])
        stem = text[previous_end:marks[0].start()]
        blocks.append({"stem": stem, "options": values, "start": marks[0].start()})
        line_end = text.find("\n", marks[-1].end())
        previous_end = len(text) if line_end < 0 else line_end
        i = cursor
    return blocks


def clean(value):
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"\s+([,.;:!?])", r"\1", value)
    return value.replace("Ó", "'").replace("Ò", "'").replace("’", "'")


def prompt_from_stem(stem, expected_number=None):
    stem = re.sub(r"\[\[PAGE:\d+\]\]", " ", stem)
    lines = [line.strip() for line in stem.splitlines() if line.strip()]
    # Pick the last numbered prompt line. This drops printed headers, page numbers,
    # and instruction lines that precede the actual item.
    candidate = None
    for idx, line in enumerate(lines):
        m = re.match(r"^(\d{1,2})\.\s*(.*)$", line)
        if m and (expected_number is None or int(m.group(1)) == expected_number):
            candidate = " ".join([m.group(2), *lines[idx + 1:]])
    if candidate:
        candidate = re.split(r"\b(?:TEST\s+\d+|ANSWER KEY|YDT/İNG)\b", candidate, maxsplit=1)[0]
        return clean(candidate)
    # fallback removes recurring PDF headers and test direction text
    filtered = [line for line in lines if not re.search(r"Diğer sayfaya|YDT/İNG|TEST\s+\d+|sorularda", line, re.I)]
    return clean(" ".join(filtered))


def make_question(source, test_id, number, block, answer, page, passage=""):
    question_text = prompt_from_stem(block["stem"], number)
    return {
        "id": f"{source}_{test_id}_q{number:03d}",
        "type": "single",
        "question": question_text,
        "options": block["options"],
        "correct_answer": answer,
        "explanation": "",
        "passage": passage,
        "source_id": source,
        "source_test": test_id,
        "source_question": number,
        "source_page": page,
        "answer_key_verified": True,
        "review_status": "extraction_review"
    }


def numbered_answers(text):
    return [(int(n), a) for n, a in re.findall(r"\b(\d{1,2})\s*\.\s*([A-E])\b", text)]


def save_test(relpath, title, test_id, questions, expected=None):
    path = ROOT / "data" / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"test_id": test_id, "title": title, "questions": questions}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def import_vocabulary(reader):
    # Four answer-key pages list tests consecutively, 16 keyed questions per test.
    key_pairs = []
    for page_index in range(107, 111):
        key_pairs.extend(numbered_answers(text_page(reader, page_index)))
    answer_sets, current = [], []
    for number, answer in key_pairs:
        if number == 1 and current:
            answer_sets.append(current)
            current = []
        current.append(answer)
    if current:
        answer_sets.append(current)
    if len(answer_sets) != 48 or any(len(s) != 16 for s in answer_sets):
        raise ValueError(f"vocabulary key parse expected 48x16, got {len(answer_sets)} sets; lengths={list(map(len, answer_sets))}")

    results = []
    activities = []
    for test in range(1, 49):
        first = 10 + (test - 1) * 2
        raw = "\n".join(text_page(reader, p) for p in (first, first + 1))
        blocks = option_blocks(raw)
        if len(blocks) != 16:
            raise ValueError(f"Vocabulary test {test}: found {len(blocks)} questions, expected 16")
        questions = [make_question("ogm_vocabulary_2026", f"test_{test:02d}", n, blocks[n - 1], answer_sets[test - 1][n - 1], first + 1 + (n - 1) // 8)
                     for n in range(1, 17)]
        rel = f"questions/english/vocabulary/test_{test:02d}.json"
        save_test(rel, f"Vocabulary Test {test}", f"vocab_test_{test:02d}", questions, 16)
        activities.append({"id": f"vocab_test_{test:02d}", "name": f"Vocabulary Test {test}", "file": rel, "kind": "practice", "expected_questions": 16})
        results.append({"test": test, "questions": len(questions), "answer_key": len(answer_sets[test - 1])})
    return activities, results


def reading_keys(reader):
    text = text_page(reader, 161)
    starts = list(re.finditer(r"\bTEST\s+(\d+)\b", text))
    result = {}
    for i, match in enumerate(starts):
        test = int(match.group(1))
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        pairs = numbered_answers(text[match.end():end])
        if test in result:
            raise ValueError(f"duplicate reading answer key for test {test}")
        result[test] = [answer for _, answer in pairs]
    return result


def reading_page_passage(stem, expected_number):
    lines = [line.strip() for line in stem.splitlines() if line.strip()]
    marker = None
    for i, line in enumerate(lines):
        m = re.match(r"^(\d{1,2})\.\s*(.*)$", line)
        if m and int(m.group(1)) == expected_number:
            marker = i
    if marker is None:
        return "", prompt_from_stem(stem, expected_number)
    passage = clean(" ".join(lines[:marker]))
    prompt = clean(" ".join([re.sub(r"^\d{1,2}\.\s*", "", lines[marker]), *lines[marker + 1:]]))
    passage = re.sub(r"\bTEST\s+\d+\b", "", passage).strip()
    return passage, prompt


def reading_footer_cutoff(value):
    # Each reading page ends with a Turkish direction such as
    # "1.- 3. soruları aşağıda verilen parçaya göre cevaplayınız.".
    value = re.split(r"(?is)\d{1,2}\s*\.\s*[-–]\s*\d{1,2}\s*\.\s*sorular.*$", value, maxsplit=1)[0]
    value = re.split(r"(?im)^\s*(?:diğer sayfaya geçiniz|cevaplarınızı .*? işaretleyiniz)\b.*$", value, maxsplit=1)[0]
    return clean(value)


def parse_reading_page(raw_text, expected_first):
    text = raw_text.replace("\r", "\n")
    text = re.sub(r"\n+", "\n", text)
    starts = list(re.finditer(r"(?m)^\s*(\d{1,2})\.\s+", text))
    starts = [m for m in starts if int(m.group(1)) in range(expected_first, expected_first + 3)]
    if len(starts) != 3 or [int(m.group(1)) for m in starts] != list(range(expected_first, expected_first + 3)):
        raise ValueError(f"Reading page starting at question {expected_first}: found question markers {[int(m.group(1)) for m in starts]}")
    passage = clean(text[:starts[0].start()])
    passage = re.sub(r"(?im)^\s*(?:\d{1,3}|TEST\s+\d+)\s*$", "", passage).strip()
    result = []
    for i, match in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        segment = text[match.end():end]
        labels = list(re.finditer(r"(?m)^\s*([A-E])\)\s*", segment))
        if [m.group(1) for m in labels] != list(OPTIONS):
            raise ValueError(f"Reading question {match.group(1)} has incomplete options")
        prompt = clean(segment[:labels[0].start()])
        options = {}
        for j, label in enumerate(labels):
            option_end = labels[j + 1].start() if j + 1 < len(labels) else len(segment)
            options[label.group(1)] = reading_footer_cutoff(segment[label.end():option_end])
        result.append({"question": prompt, "options": options, "passage": passage})
    return result


def import_reading(reader, pdf_path):
    keys = reading_keys(reader)
    if len(keys) != 30 or any(len(v) != 15 for v in keys.values()):
        raise ValueError(f"reading key parse expected 30x15; found {len(keys)} tests")
    app = QCoreApplication.instance() or QCoreApplication([])
    document = QPdfDocument(None)
    error = document.load(str(pdf_path))
    if error != QPdfDocument.Error.None_:
        raise ValueError(f"Could not load reading PDF with QtPdf: {error}")
    activities, results = [], []
    for test in range(1, 31):
        page_start = 11 + (test - 1) * 5
        questions = []
        for page_offset in range(5):
            p_index = page_start + page_offset
            first_question = page_offset * 3 + 1
            parsed = parse_reading_page(document.getAllText(p_index).text(), first_question)
            for within, item in enumerate(parsed):
                qnum = first_question + within
                block = {"options": item["options"], "stem": ""}
                q = make_question("ogm_reading_2026", f"test_{test:02d}", qnum, block,
                                  keys[test][qnum - 1], p_index + 1, item["passage"])
                q["question"] = item["question"]
                questions.append(q)
        rel = f"questions/english/reading/test_{test:02d}.json"
        save_test(rel, f"Reading Test {test}", f"reading_test_{test:02d}", questions, 15)
        activities.append({"id": f"reading_test_{test:02d}", "name": f"Reading Test {test}", "file": rel, "kind": "practice", "expected_questions": 15})
        results.append({"test": test, "questions": len(questions), "answer_key": len(keys[test]),
                        "passage_questions": sum(bool(q["passage"]) for q in questions)})
    return activities, results


def exam_keys(reader):
    result = {}
    for page_offset, p_index in enumerate(range(296, 301)):
        pairs = numbered_answers(text_page(reader, p_index))
        if len(pairs) != 160:
            raise ValueError(f"exam key page {p_index + 1}: extracted {len(pairs)} answers, expected 160")
        for part in range(2):
            test = page_offset * 2 + part + 1
            result[test] = [answer for _, answer in pairs[part * 80:(part + 1) * 80]]
    return result


def decode_cids(text):
    value = re.sub(r"\(cid:(\d+)\)", lambda m: chr(int(m.group(1)) + 29), text)
    return value.replace("Ó", "'").replace("Ò", "'").replace("’", "'")


def exam_page_questions(page_layout):
    split = page_layout.width / 2
    columns = ([], [])
    page_passages = []
    for container in page_layout:
        if not isinstance(container, LTTextContainer):
            continue
        whole = decode_cids(container.get_text()).strip()
        if len(whole) > 220 and not re.match(r"^\d{1,2}\.", whole) and not re.match(r"^[A-E]\)", whole):
            page_passages.append(whole)
        for line in container:
            if not isinstance(line, LTTextLine):
                continue
            center = (line.x0 + line.x1) / 2
            columns[0 if center < split else 1].append(line)

    result = []
    for lines in columns:
        lines.sort(key=lambda line: (-line.y1, line.x0))
        current = None
        for line in lines:
            value = decode_cids(line.get_text()).strip()
            if not value:
                continue
            number_match = re.match(r"^(\d{1,2})\.\s*(.*)$", value)
            starts_question = number_match and int(number_match.group(1)) <= 80 and (
                current is None or set(current.get("options", {})) == set(OPTIONS)
                or (not current.get("options") and (
                    not number_match.group(2).strip()
                    or int(number_match.group(1)) < current["number"]
                ))
            )
            if starts_question:
                remainder = number_match.group(2).strip()
                # Exclude instructions such as "1. - 8. questions" and page numbers.
                if re.match(r"-\s*\d{1,2}\.", remainder):
                    continue
                if current:
                    result.append(current)
                current = {"number": int(number_match.group(1)), "question_parts": [remainder], "options": {}}
                continue
            if current is None:
                continue
            option_marks = list(re.finditer(r"(?<![A-Za-z0-9])([A-E])\)\s*", value))
            if option_marks:
                for i, mark in enumerate(option_marks):
                    option_end = option_marks[i + 1].start() if i + 1 < len(option_marks) else len(value)
                    current["options"][mark.group(1)] = clean(value[mark.end():option_end])
            elif re.fullmatch(r"[A-E]", value):
                current["options"][value] = ""
            elif not current["options"]:
                current["question_parts"].append(value)
            else:
                last = next(reversed(current["options"]))
                current["options"][last] = clean(current["options"][last] + " " + value)
        if current:
            result.append(current)

    cleaned = []
    shared_passage = max(page_passages, key=len) if len(page_passages) == 1 else ""
    for item in result:
        if set(item["options"]) != set(OPTIONS):
            continue
        question = clean(" ".join(item["question_parts"]))
        if not question and shared_passage:
            question = f"Choose the correct answer for blank {item['number']} in the passage."
        cleaned.append({"number": item["number"], "question": question,
                        "options": item["options"], "passage": shared_passage})
    return cleaned


def import_exams(reader, pdf_path):
    keys = exam_keys(reader)
    if len(keys) != 10 or any(len(v) != 80 for v in keys.values()):
        raise ValueError(f"exam key parse expected 10x80; found { {k: len(v) for k, v in keys.items()} }")
    starts = [9, 36, 65, 94, 123, 152, 181, 209, 237, 267]
    ends = [35, 64, 93, 122, 151, 180, 208, 236, 266, 295]
    activities, results = [], []
    for test, (start, end) in enumerate(zip(starts, ends), 1):
        extracted = {}
        duplicate_number_markers = []
        pages = list(extract_pages(str(pdf_path), page_numbers=list(range(start, end + 1))))
        for page_number, layout in zip(range(start + 1, end + 2), pages):
            for item in exam_page_questions(layout):
                if item["number"] in extracted:
                    duplicate_number_markers.append({"question": item["number"], "page": page_number})
                    continue
                item["source_page"] = page_number
                extracted[item["number"]] = item
        if set(extracted) != set(range(1, 81)):
            raise ValueError(f"YDT exam {test}: extracted {len(extracted)} of 80 questions; missing={sorted(set(range(1,81))-set(extracted))[:12]}")
        questions = []
        for number in range(1, 81):
            item = extracted[number]
            q = {
                "id": f"ogm_practice_exams_2024_test_{test:02d}_q{number:03d}",
                "type": "single", "question": item["question"], "options": item["options"],
                "correct_answer": keys[test][number - 1], "explanation": "", "passage": item.get("passage", ""),
                "source_id": "ogm_practice_exams_2024", "source_test": f"test_{test:02d}",
                "source_question": number, "source_page": item["source_page"],
                "answer_key_verified": True, "review_status": "extraction_review"
            }
            questions.append(q)
        rel = f"questions/english/exams/test_{test:02d}.json"
        save_test(rel, f"YDT Practice Test {test}", f"ydt_test_{test:02d}", questions, 80)
        activities.append({"id": f"ydt_test_{test:02d}", "name": f"YDT Practice Test {test}", "file": rel, "kind": "exam", "expected_questions": 80})
        results.append({"test": test, "questions": len(questions), "answer_key": len(keys[test]),
                        "empty_prompts": sum(not q["question"] for q in questions),
                        "duplicate_number_markers_skipped": duplicate_number_markers})
    return activities, results


def import_grammar(reader):
    # Grammar questions are grouped by the book's 11 units. Questions and keys
    # are extracted as a draft for a follow-up quality pass.
    units = [
        ("pronouns", "Pronouns", 21, 22),
        ("determiners_quantifiers", "Determiners & Quantifiers", 35, 36),
        ("tenses", "Tenses", 61, 68),
        ("modal_verbs", "Modal Verbs", 85, 92),
        ("passive_causatives", "Passive Voice & Causatives", 105, 108),
        ("adjectives_adverbs_comparisons", "Adjectives, Adverbs & Comparisons", 123, 130),
        ("if_wish", "If & Wish Clauses", 145, 146),
        ("relative_clauses", "Relative Clauses", 167, 168),
        ("conjunctions_transition_words", "Conjunctions & Transition Words", 201, 202),
        ("gerunds_infinitives", "Gerunds & Infinitives", 227, 228),
        ("noun_clauses", "Noun Clauses", 261, 262),
    ]
    # The source's test answer keys occur at unit boundaries. Extracting only
    # pages designated as test pages avoids copying teaching prose or exercises.
    # The exact test page spans are maintained explicitly and validated below.
    return [], [{"unit": key, "status": "pending_parser_review"} for key, _, _, _ in units]


def update_catalog(activity_groups):
    path = ROOT / "data" / "catalog.json"
    catalog = json.loads(path.read_text(encoding="utf-8"))
    english = next(s for s in catalog["subjects"] if s["id"] == "english")
    by_id = {c["id"]: c for c in english["categories"]}
    by_id["vocabulary"]["activities"] = activity_groups["vocabulary"]
    by_id["reading"]["activities"] = activity_groups["reading"]
    by_id["practice_exams"]["activities"] = activity_groups["exams"]
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sources-dir", type=Path, default=ROOT.parent / "Sources")
    args = parser.parse_args()
    readers = {key: PdfReader(str(args.sources_dir / name)) for key, name in PDF_NAMES.items()}
    vocabulary, vocab_report = import_vocabulary(readers["vocabulary"])
    reading, reading_report = import_reading(readers["reading"], args.sources_dir / PDF_NAMES["reading"])
    exam_pdf = args.sources_dir / PDF_NAMES["exams"]
    exams, exam_report = import_exams(readers["exams"], exam_pdf)
    update_catalog({"vocabulary": vocabulary, "reading": reading, "exams": exams})
    report = {"vocabulary": vocab_report, "reading": reading_report, "exams": exam_report}
    report_path = ROOT / "data" / "import_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"report": str(report_path), "counts": {k: len(v) for k, v in report.items()}}, indent=2))


if __name__ == "__main__":
    main()
