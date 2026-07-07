"""Medallion data pipeline (Bronze -> Silver -> Gold) on DuckDB + the
end-to-end orchestration that ties QC -> preprocess -> classify -> triage.

Bronze : raw image reference + capture metadata
Silver : cleaned, structured QC + model output
Gold   : triage decision + fields consumed by the dashboard
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass

import duckdb
import numpy as np
from PIL import Image

import config
from app.preprocessing import quality_gate, preprocess, QCResult
from app.inference import get_classifier, Prediction
from app.triage import triage as run_triage, Triage
from app.flex import build_flex


# ---------------- DuckDB schema ----------------
def _conn():
    return duckdb.connect(str(config.WAREHOUSE))


def init_db():
    con = _conn()
    con.execute("""
        CREATE TABLE IF NOT EXISTS bronze (
            record_id VARCHAR PRIMARY KEY,
            user_id   VARCHAR,
            station   VARCHAR,
            image_path VARCHAR,
            width INTEGER, height INTEGER,
            captured_at TIMESTAMP
        );
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS silver (
            record_id VARCHAR PRIMARY KEY,
            qc_passed BOOLEAN,
            qc_reason VARCHAR,
            blur DOUBLE, brightness DOUBLE,
            pred_label VARCHAR,
            confidence DOUBLE,
            probs JSON,
            model_mode VARCHAR
        );
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS gold (
            record_id VARCHAR PRIMARY KEY,
            user_id VARCHAR,
            station VARCHAR,
            captured_at TIMESTAMP,
            pred_label VARCHAR,
            confidence DOUBLE,
            triage_level VARCHAR,
            refer BOOLEAN
        );
    """)
    con.close()


# ---------------- Result object ----------------
@dataclass
class PipelineResult:
    record_id: str
    qc: QCResult
    prediction: Prediction | None
    triage: Triage | None
    flex: dict | None

    @property
    def rejected(self) -> bool:
        return not self.qc.passed


# ---------------- Orchestration ----------------
def run_pipeline(image_rgb: np.ndarray, user_id: str = "anon",
                 station: str = "unknown") -> PipelineResult:
    init_db()
    rid = uuid.uuid4().hex[:12]
    now = datetime.now(timezone.utc)

    # --- Bronze: persist raw image + metadata ---
    img_path = config.BRONZE_DIR / f"{rid}.jpg"
    Image.fromarray(image_rgb).save(img_path, quality=90)
    h, w = image_rgb.shape[:2]
    con = _conn()
    con.execute("INSERT INTO bronze VALUES (?,?,?,?,?,?,?)",
                [rid, user_id, station, str(img_path), w, h, now])

    # --- QC gate ---
    qc = quality_gate(image_rgb)
    if not qc.passed:
        con.execute(
            "INSERT INTO silver VALUES (?,?,?,?,?,?,?,?,?)",
            [rid, False, qc.reason, qc.blur, qc.brightness, None, None, None, None])
        con.close()
        return PipelineResult(rid, qc, None, None, None)

    # --- Silver: preprocess + classify ---
    chw = preprocess(image_rgb)
    pred = get_classifier().predict(image_rgb, chw)
    con.execute(
        "INSERT INTO silver VALUES (?,?,?,?,?,?,?,?,?)",
        [rid, True, qc.reason, qc.blur, qc.brightness,
         pred.label, pred.confidence, json.dumps(pred.probs), pred.mode])

    # --- Gold: triage + dashboard fields ---
    tri = run_triage(pred)
    con.execute("INSERT INTO gold VALUES (?,?,?,?,?,?,?,?)",
                [rid, user_id, station, now, pred.label, pred.confidence,
                 tri.level, tri.refer])
    con.close()

    flex = build_flex(tri, pred)
    return PipelineResult(rid, qc, pred, tri, flex)


# ---------------- Dashboard aggregates ----------------
def gold_summary() -> dict:
    init_db()
    con = _conn()
    total = con.execute("SELECT COUNT(*) FROM gold").fetchone()[0]
    by_level = dict(con.execute(
        "SELECT triage_level, COUNT(*) FROM gold GROUP BY 1").fetchall())
    by_class = dict(con.execute(
        "SELECT pred_label, COUNT(*) FROM gold GROUP BY 1").fetchall())
    by_station = con.execute(
        "SELECT station, COUNT(*) c, "
        "SUM(CASE WHEN triage_level='red' THEN 1 ELSE 0 END) reds "
        "FROM gold GROUP BY 1 ORDER BY c DESC").fetchall()
    con.close()
    return {"total": total, "by_level": by_level,
            "by_class": by_class, "by_station": by_station}
