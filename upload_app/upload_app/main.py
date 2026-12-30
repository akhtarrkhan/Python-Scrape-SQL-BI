"""Web app: serves the page and receives the CSV. Start it with:  py -m uvicorn main:app"""

from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import database
from validation import FileError, validate

HERE = Path(__file__).parent
MAX_BYTES = 5 * 1024 * 1024
load_dotenv(HERE / ".env")


@asynccontextmanager
async def start(app: FastAPI):
    database.create_tables()
    yield


app = FastAPI(title="Incident upload", lifespan=start)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.exception_handler(psycopg.OperationalError)
def database_down(request: Request, error: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"detail": "Can't reach Postgres. Is it running?"})


def check_upload(file: UploadFile) -> dict:
    content = file.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "The file is larger than 5 MB.")
    try:
        return validate(content)
    except FileError as error:
        raise HTTPException(400, str(error))


def report(groups: dict) -> dict:
    return {"new": len(groups["new"]), "updated": len(groups["updated"]),
            "same": len(groups["same"]), "rejected": groups["rejected"],
            "warnings": groups["warnings"]}


@app.get("/")
def page():
    return FileResponse(HERE / "static" / "index.html")


@app.get("/api/summary")
def get_summary():
    with database.connect() as conn:
        return database.summary(conn)


@app.post("/api/validate")
def validate_only(file: UploadFile):
    """Check the file and report back. Saves nothing."""
    result = check_upload(file)
    with database.connect() as conn:
        return report(database.compare(conn, result))


@app.post("/api/load")
def load(file: UploadFile):
    """Check the file again, then save it. The browser's word is never trusted."""
    result = check_upload(file)
    with database.connect() as conn:
        groups = database.compare(conn, result)
        if not (groups["new"] or groups["updated"]):
            raise HTTPException(409, "Nothing to load: no new or changed rows in this file.")
        upload_id = database.save(conn, file.filename or "upload.csv", groups)
    return {"upload_id": upload_id, **report(groups)}
