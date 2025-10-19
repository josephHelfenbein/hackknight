"""
Session Analysis Server - FastAPI endpoint for Gemini analysis
"""
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.middleware.cors import CORSMiddleware
import json
import os
from pathlib import Path
from session_analyzer import analyze_session

app = FastAPI()

# Enable CORS for Electron
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create sessions directory
SESSIONS_DIR = Path("sessions")
SESSIONS_DIR.mkdir(exist_ok=True)

@app.post("/analyze-session")
async def analyze_session_endpoint(
    video: UploadFile = File(...),
    events: str = Form(...),
    session_id: str = Form(...)
):
    """Analyze a trading session with Gemini"""
    
    print(f"\n📊 Analyzing session {session_id}")
    
    # Save video
    video_path = SESSIONS_DIR / f"{session_id}.webm"
    with open(video_path, "wb") as f:
        content = await video.read()
        f.write(content)
    
    print(f"✅ Video saved: {video_path} ({len(content)} bytes)")
    
    # Parse events
    event_list = json.loads(events)
    print(f"✅ Events parsed: {len(event_list)} events")
    
    # Analyze with Gemini (sync call)
    summary = analyze_session(str(video_path), event_list, session_id)
    
    print(f"✅ Analysis complete")
    print(f"   Score: {summary.get('overall_score')}/10")
    print(f"   Good: {len(summary.get('good_actions', []))}")
    print(f"   Bad: {len(summary.get('bad_actions', []))}")
    
    return {
        "success": True,
        "summary": summary,
        "video_path": str(video_path)
    }

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "ok", "service": "session_analyzer"}

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Session Analysis Server...")
    print("   Endpoint: http://localhost:8000/analyze-session")
    print("   Health: http://localhost:8000/health")
    uvicorn.run(app, host="0.0.0.0", port=8000)
