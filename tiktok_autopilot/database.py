import aiosqlite
import json
from datetime import datetime
from typing import Optional

DB_PATH = "tiktok_autopilot.db"


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                stage TEXT,
                error TEXT,
                script_data TEXT,
                output_path TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def create_job(job_id: str, topic: str) -> dict:
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO jobs (id, topic, status, stage, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (job_id, topic, "pending", "queued", now, now)
        )
        await db.commit()
    return await get_job(job_id)


async def update_job(job_id: str, **kwargs):
    kwargs["updated_at"] = datetime.utcnow().isoformat()
    if "script_data" in kwargs and isinstance(kwargs["script_data"], dict):
        kwargs["script_data"] = json.dumps(kwargs["script_data"])
    fields = ", ".join(f"{k} = ?" for k in kwargs)
    values = list(kwargs.values()) + [job_id]
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(f"UPDATE jobs SET {fields} WHERE id = ?", values)
        await db.commit()


async def get_job(job_id: str) -> Optional[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)) as cursor:
            row = await cursor.fetchone()
            if row is None:
                return None
            job = dict(row)
            if job.get("script_data"):
                try:
                    job["script_data"] = json.loads(job["script_data"])
                except Exception:
                    pass
            return job


async def get_all_jobs() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM jobs ORDER BY created_at DESC") as cursor:
            rows = await cursor.fetchall()
            jobs = []
            for row in rows:
                job = dict(row)
                if job.get("script_data"):
                    try:
                        job["script_data"] = json.loads(job["script_data"])
                    except Exception:
                        pass
                jobs.append(job)
            return jobs
