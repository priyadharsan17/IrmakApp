"""Seed and update the writable per-machine copy of application data."""

import copy
import hashlib
import json
import os
import shutil
from pathlib import Path


MANIFEST_NAME = ".bundled_data_manifest.json"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp")
    shutil.copy2(source, temporary)
    os.replace(temporary, destination)


def _write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _merge_items(target_items, bundled_items, child_key=None):
    """Merge packaged items by stable ID, preserving user-only entries and order."""
    if not isinstance(target_items, list):
        target_items = []
    if not isinstance(bundled_items, list):
        return target_items

    by_id = {str(item.get("id")): item for item in target_items
             if isinstance(item, dict) and item.get("id")}
    for bundled in bundled_items:
        if not isinstance(bundled, dict) or not bundled.get("id"):
            continue
        item_id = str(bundled["id"])
        current = by_id.get(item_id)
        if current is None:
            current = copy.deepcopy(bundled)
            target_items.append(current)
            by_id[item_id] = current
            continue
        if child_key:
            children = current.get(child_key, [])
            bundled_children = bundled.get(child_key, [])
            current.update({k: copy.deepcopy(v) for k, v in bundled.items() if k != child_key})
            nested_child_key = "activities" if child_key == "categories" else None
            current[child_key] = _merge_items(children, bundled_children, nested_child_key)
        else:
            current.update(copy.deepcopy(bundled))
    return target_items


def _merge_catalog(bundled_path: Path, user_path: Path) -> None:
    bundled = json.loads(bundled_path.read_text(encoding="utf-8"))
    if not user_path.is_file():
        _write_json(user_path, bundled)
        return
    current = json.loads(user_path.read_text(encoding="utf-8"))
    if not isinstance(current, dict) or not isinstance(bundled, dict):
        raise ValueError("catalog files must contain JSON objects")

    merged = copy.deepcopy(current)
    for key, value in bundled.items():
        if key not in ("subjects", "sources", "catalog_version") and key not in merged:
            merged[key] = copy.deepcopy(value)
    merged["catalog_version"] = max(
        int(current.get("catalog_version", 0) or 0),
        int(bundled.get("catalog_version", 0) or 0),
    )
    merged["sources"] = _merge_items(current.get("sources", []), bundled.get("sources", []))

    subjects = _merge_items(current.get("subjects", []), bundled.get("subjects", []), "categories")
    bundled_subjects = {str(s.get("id")): s for s in bundled.get("subjects", []) if isinstance(s, dict)}
    for subject in subjects:
        packed_subject = bundled_subjects.get(str(subject.get("id")))
        if not packed_subject:
            continue
        packed_categories = {str(c.get("id")): c for c in packed_subject.get("categories", [])
                             if isinstance(c, dict)}
        for category in subject.get("categories", []):
            packed_category = packed_categories.get(str(category.get("id")))
            if not packed_category:
                continue
            if isinstance(packed_category.get("activities"), list):
                category["activities"] = _merge_items(
                    category.get("activities", []), packed_category["activities"]
                )
    merged["subjects"] = subjects

    if merged != current:
        _write_json(user_path, merged)


def initialize_user_data(app_dir: Path, user_data_dir: Path) -> Path:
    """Copy bundled data to UserData and sync new/updated packaged files safely.

    Files that still match the previously bundled version receive package updates.
    User-edited files and user-added catalog entries are retained. New packaged
    files and catalog IDs are added automatically.
    """
    app_dir = Path(app_dir).resolve()
    user_data_dir = Path(user_data_dir).resolve()
    bundled_data = app_dir / "data"
    user_data_dir.mkdir(parents=True, exist_ok=True)
    user_data = user_data_dir / "data"
    user_data.mkdir(parents=True, exist_ok=True)

    manifest_path = user_data_dir / MANIFEST_NAME
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            manifest = {}
    except (OSError, json.JSONDecodeError):
        manifest = {}
    previous_files = manifest.get("files", {})
    if not isinstance(previous_files, dict):
        previous_files = {}

    current_files = {}
    for source in sorted(path for path in bundled_data.rglob("*") if path.is_file()):
        relative = source.relative_to(bundled_data).as_posix()
        destination = user_data.joinpath(*Path(relative).parts)
        bundled_hash = _sha256(source)
        previous_hash = previous_files.get(relative)

        if not destination.exists():
            _atomic_copy(source, destination)
        elif previous_hash and _sha256(destination) == previous_hash and previous_hash != bundled_hash:
            _atomic_copy(source, destination)
        current_files[relative] = bundled_hash

    _merge_catalog(bundled_data / "catalog.json", user_data / "catalog.json")
    _write_json(manifest_path, {"files": current_files})

    # Migrate the old in-project database only when no persistent DB exists yet.
    old_database = app_dir / "database" / "exam_data.db"
    persistent_database = user_data_dir / "exam_data.db"
    if not persistent_database.exists() and old_database.is_file():
        _atomic_copy(old_database, persistent_database)

    return user_data
