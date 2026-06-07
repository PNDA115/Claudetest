import asyncio
import os
import shutil
import uuid
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import database
from config import OUTPUT_DIR
from pipeline.assembler import assemble_video
from pipeline.captions import generate_srt
from pipeline.footage import download_footage
from pipeline.music import select_music
from pipeline.script_gen import generate_script
from pipeline.voiceover import generate_voiceover


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.init_db()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUTPUT_DIR, "approved"), exist_ok=True)
    yield


app = FastAPI(title="TikTok Autopilot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Models ────────────────────────────────────────────────────────────────────

class GenerateRequest(BaseModel):
    topic: str


# ── Pipeline ──────────────────────────────────────────────────────────────────

async def run_pipeline(job_id: str, topic: str):
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    clips_dir = os.path.join(job_dir, "clips")
    os.makedirs(clips_dir, exist_ok=True)

    try:
        # Stage 1: Script
        await database.update_job(job_id, status="running", stage="script")
        script_data = await generate_script(topic)
        await database.update_job(job_id, script_data=script_data, stage="script_done")

        # Stage 2: Voiceover
        await database.update_job(job_id, stage="voiceover")
        voiceover_path = os.path.join(job_dir, "voiceover.mp3")
        all_lines = [script_data["hook"]] + script_data["script"]
        await generate_voiceover(all_lines, voiceover_path)
        await database.update_job(job_id, stage="voiceover_done")

        # Stage 3: Footage
        await database.update_job(job_id, stage="footage")
        clip_info = await download_footage(script_data["pexels_search_terms"], clips_dir)
        await database.update_job(job_id, stage="footage_done")

        # Stage 4: Music
        await database.update_job(job_id, stage="music")
        music_path = select_music(script_data["music_mood"])
        await database.update_job(job_id, stage="music_done")

        # Stage 5: Captions
        await database.update_job(job_id, stage="captions")
        captions_path = os.path.join(job_dir, "captions.srt")
        generate_srt(script_data["hook"], script_data["script"], captions_path)
        await database.update_job(job_id, stage="captions_done")

        # Stage 6: Assembly
        await database.update_job(job_id, stage="assembly")
        output_path = os.path.join(job_dir, "final.mp4")
        duration = float(script_data.get("total_duration_estimate", 45))
        await assemble_video(
            clip_info=clip_info,
            voiceover_path=voiceover_path,
            captions_path=captions_path,
            output_path=output_path,
            music_path=music_path,
            target_duration=duration,
        )

        await database.update_job(
            job_id,
            status="ready",
            stage="done",
            output_path=output_path,
        )

    except Exception as exc:
        await database.update_job(
            job_id,
            status="failed",
            stage="error",
            error=str(exc),
        )


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("static/index.html") as f:
        return f.read()


@app.post("/generate")
async def generate(req: GenerateRequest, background_tasks: BackgroundTasks):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic cannot be empty")
    job_id = str(uuid.uuid4())
    await database.create_job(job_id, req.topic.strip())
    background_tasks.add_task(run_pipeline, job_id, req.topic.strip())
    return {"job_id": job_id}


@app.get("/status/{job_id}")
async def get_status(job_id: str):
    job = await database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.get("/preview/{job_id}")
async def preview_video(job_id: str):
    job = await database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    output_path = job.get("output_path")
    if not output_path or not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail="Video not yet available")
    return FileResponse(output_path, media_type="video/mp4")


@app.post("/approve/{job_id}")
async def approve_job(job_id: str):
    job = await database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job["status"] != "ready":
        raise HTTPException(status_code=400, detail="Job is not ready for approval")

    src = job["output_path"]
    approved_dir = os.path.join(OUTPUT_DIR, "approved")
    os.makedirs(approved_dir, exist_ok=True)
    dest = os.path.join(approved_dir, f"{job_id}.mp4")
    shutil.copy2(src, dest)

    await database.update_job(job_id, status="approved", output_path=dest)
    return {"status": "approved", "path": dest}


@app.post("/reject/{job_id}")
async def reject_job(job_id: str):
    job = await database.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job_dir = os.path.join(OUTPUT_DIR, job_id)
    if os.path.exists(job_dir):
        shutil.rmtree(job_dir, ignore_errors=True)

    await database.update_job(job_id, status="rejected", output_path=None)
    return {"status": "rejected"}


@app.get("/jobs")
async def list_jobs():
    return await database.get_all_jobs()
