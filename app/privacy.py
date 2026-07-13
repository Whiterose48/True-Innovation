"""PDPA / privacy layer — required before real users.

Intraoral photos and a LINE user id are personal (and health-related) data
under Thailand's PDPA. This module enforces privacy-by-design:

  - the raw LINE user id is NEVER stored; only a salted hash (pseudonym)
  - image processing requires explicit, versioned CONSENT first
  - users can erase all their data ("right to be forgotten")
  - a retention cutoff purges old records/images

The salt is generated once and kept in .env (PRIVACY_SALT). Losing it makes
the pseudonyms unlinkable — which is fine for privacy but means consent has to
be re-collected, so we persist it.
"""
from __future__ import annotations

import hashlib
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb

import config

_ENV = config.ROOT / ".env"


def _get_salt() -> str:
    salt = os.getenv("PRIVACY_SALT")
    if salt:
        return salt
    # env var not loaded (e.g. a script that didn't call load_dotenv). Read the
    # .env FILE directly before regenerating — otherwise every such script would
    # mint a new salt, breaking consent pseudonyms. Use the first line only.
    if _ENV.exists():
        for line in _ENV.read_text().splitlines():
            if line.startswith("PRIVACY_SALT=") and line.split("=", 1)[1].strip():
                salt = line.split("=", 1)[1].strip()
                os.environ["PRIVACY_SALT"] = salt
                return salt
    # truly absent -> generate once, persist to .env
    salt = secrets.token_hex(16)
    try:
        with open(_ENV, "a") as f:
            f.write(f"\nPRIVACY_SALT={salt}\n")
    except OSError:
        pass
    os.environ["PRIVACY_SALT"] = salt
    print("[privacy] generated PRIVACY_SALT (saved to .env)")
    return salt


def pseudonym(user_id: str) -> str:
    """Stable, non-reversible pseudonym for a LINE user id."""
    h = hashlib.sha256((_get_salt() + (user_id or "")).encode()).hexdigest()
    return "u_" + h[:16]


def _conn(retries: int = 25, wait: float = 0.2):
    for attempt in range(retries):
        try:
            return duckdb.connect(str(config.WAREHOUSE))
        except duckdb.IOException:
            if attempt == retries - 1:
                raise
            time.sleep(wait)


def init():
    con = _conn()
    con.execute("""
        CREATE TABLE IF NOT EXISTS consent (
            user_hash VARCHAR PRIMARY KEY,
            version   VARCHAR,
            consented_at TIMESTAMP
        );
    """)
    con.close()


def has_consent(user_id: str) -> bool:
    """True only if this user accepted the CURRENT privacy-notice version."""
    init()
    con = _conn()
    row = con.execute(
        "SELECT version FROM consent WHERE user_hash = ?",
        [pseudonym(user_id)]).fetchone()
    con.close()
    return bool(row) and row[0] == config.PRIVACY_VERSION


def record_consent(user_id: str):
    init()
    con = _conn()
    con.execute(
        "INSERT INTO consent VALUES (?,?,?) "
        "ON CONFLICT (user_hash) DO UPDATE SET version = excluded.version, "
        "consented_at = excluded.consented_at",
        [pseudonym(user_id), config.PRIVACY_VERSION,
         datetime.now(timezone.utc)])
    con.close()


def erase(user_id: str) -> int:
    """Delete every record + stored image for this user. Returns images removed."""
    init()
    uh = pseudonym(user_id)
    con = _conn()
    rows = con.execute(
        "SELECT record_id, image_path FROM bronze WHERE user_id = ?", [uh]
    ).fetchall()
    removed = 0
    for _, p in rows:
        try:
            if p and Path(p).exists():
                Path(p).unlink()
                removed += 1
        except OSError:
            pass
    ids = [r[0] for r in rows]
    if ids:
        ph = ",".join("?" * len(ids))
        con.execute(f"DELETE FROM silver WHERE record_id IN ({ph})", ids)
    con.execute("DELETE FROM bronze WHERE user_id = ?", [uh])
    con.execute("DELETE FROM gold WHERE user_id = ?", [uh])
    con.execute("DELETE FROM consent WHERE user_hash = ?", [uh])
    con.close()
    return removed


def purge_expired() -> int:
    """Delete records + images older than RETENTION_DAYS. Returns images removed."""
    init()
    con = _conn()
    cutoff = f"now() - INTERVAL {int(config.RETENTION_DAYS)} DAY"
    old = con.execute(
        f"SELECT image_path FROM bronze WHERE captured_at < {cutoff}").fetchall()
    removed = 0
    for (p,) in old:
        try:
            if p and Path(p).exists():
                Path(p).unlink()
                removed += 1
        except OSError:
            pass
    con.execute(f"DELETE FROM bronze WHERE captured_at < {cutoff}")
    con.execute(f"DELETE FROM gold WHERE captured_at < {cutoff}")
    con.close()
    return removed


PRIVACY_NOTICE = (
    "🔒 ความเป็นส่วนตัว (PDPA)\n\n"
    "ก่อนเริ่มใช้ Smile Buddy โปรดทราบ:\n"
    "• เราประมวลผลรูปช่องปากเพื่อคัดกรองเบื้องต้นเท่านั้น\n"
    "• ค่าเริ่มต้น: ไม่เก็บรูปของคุณไว้ (ประมวลผลแล้วลบทันที)\n"
    "• ไม่เก็บ LINE ID จริง — ใช้รหัสนิรนามแทน\n"
    "• เก็บเฉพาะผลคัดกรองแบบไม่ระบุตัวตน เพื่อสถิติชุมชน\n"
    "• คุณขอลบข้อมูลได้ทุกเมื่อ พิมพ์ \"ลบข้อมูลของฉัน\"\n"
    "• เป็นเครื่องมือให้ความรู้/คัดกรอง ไม่ใช่การวินิจฉัย\n\n"
    "พิมพ์ \"ยินยอม\" เพื่อยอมรับและเริ่มใช้งาน"
)
