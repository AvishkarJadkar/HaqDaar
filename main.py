"""
HaqDaar — FastAPI Application
Connects the Qwen Agent orchestrator to HTTP endpoints.
"""
from fastapi import FastAPI, UploadFile, File
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import logging
import uvicorn
import os
import shutil

from core.orchestrator import chat_with_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="HaqDaar API", description="Government Schemes AI Agent")

# Mount mock portal for testing
if os.path.exists("tests/mock_gov_portal.html"):
    @app.get("/mock-portal")
    async def mock_portal():
        from fastapi.responses import FileResponse
        return FileResponse("tests/mock_gov_portal.html")

# Create uploads directory
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Endpoint for uploading document images for OCR."""
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    logger.info(f"File uploaded to {file_path}")
    return {"file_path": os.path.abspath(file_path), "filename": file.filename}

# In-memory session storage (replace with Redis/DB for production)
sessions: dict[str, list[dict]] = {}


class ChatRequest(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    response: str
    user_id: str


@app.get("/")
async def root():
    return {"message": "Welcome to HaqDaar API"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Main chat endpoint — sends message to Qwen Agent."""
    history = sessions.get(request.user_id, [])
    
    response_text, updated_history = await chat_with_agent(request.message, history)
    
    sessions[request.user_id] = updated_history
    
    return ChatResponse(response=response_text, user_id=request.user_id)


@app.get("/status/{user_id}")
async def get_status(user_id: str):
    """Returns conversation history for a user."""
    history = sessions.get(user_id, [])
    return {"user_id": user_id, "turns": len(history), "history": history}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
