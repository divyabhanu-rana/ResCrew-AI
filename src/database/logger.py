"""
Logging + evaluation sheet export.
Every pipeline run is written to the `logs` table; export_eval_sheet()
flattens that table into a CSV with an empty `human_review` column so a
person can manually annotate correctness for offline evaluation.
"""
import csv

from src import config
from src.database.sqlite_db import DisasterDB
from src.models.schemas import PipelineResult


def log_pipeline_run(db: DisasterDB, result: PipelineResult):
    db.insert_log(
        session_id=result.session_id,
        input_text=result.raw_input,
        need_type=result.extraction.need_type if result.extraction else None,
        urgency=result.extraction.urgency if result.extraction else None,
        matched=result.match.matched if result.match else False,
        confidence=result.extraction.confidence if result.extraction else None,
        success=result.success,
        used_fallback=result.used_fallback,
        latency_ms=result.latency_ms,
        error="; ".join(result.errors) if result.errors else None,
    )


def export_eval_sheet(db: DisasterDB, path: str = config.EVAL_SHEET_CSV):
    logs = db.get_logs(limit=10000)
    fieldnames = [
        "id", "session_id", "timestamp", "input_text", "need_type", "urgency",
        "matched", "confidence", "success", "used_fallback", "latency_ms",
        "error", "human_review", "notes",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in logs:
            row["human_review"] = ""
            row["notes"] = ""
            writer.writerow({k: row.get(k, "") for k in fieldnames})
    return path
