"""
Session Analyzer - Uses Gemini to analyze trading sessions
"""
import os
import json
import google.generativeai as genai
from typing import Dict, Any, List
import time

# Configure Gemini
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

class SessionAnalyzer:
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not set")
        self.client = genai.Client(api_key=GEMINI_API_KEY)
    
    def analyze_session(
        self,
        video_path: str,
        events: List[Dict[str, Any]],
        session_id: str
    ) -> Dict[str, Any]:
        """Analyze trading session with video + events"""
        
        print(f"[Gemini] Analyzing session {session_id}")
        print(f"[Gemini] Video: {video_path}")
        print(f"[Gemini] Events: {len(events)}")
        
        # Upload video using Files API
        try:
            print("[Gemini] Uploading video with Files API...")
            video_file = self.client.files.upload(file=video_path)
            print(f"[Gemini] Video uploaded: {video_file.name}")
            print(f"[Gemini] File URI: {video_file.uri}")
        except Exception as e:
            print(f"[Gemini] Video upload failed: {e}")
            # Continue without video
            video_file = None
        
        # Create context from events
        event_summary = self._summarize_events(events)
        
        # Prompt for analysis
        prompt = f"""
Analyze this trading session and provide actionable feedback.

SESSION EVENTS (Toast notifications shown to user):
{event_summary}

Provide a JSON response with:
1. What the trader did WELL (good_actions)
2. What the trader did POORLY (bad_actions)
3. Neutral observations (neutral_actions)
4. Overall performance score (0-10)

Focus on:
- Following trading rules
- Emotional control (rapid clicking, hesitation)
- Entry/exit timing
- Risk management
- Discipline

Format as JSON:
{{
  "duration_minutes": 15,
  "total_events": 23,
  "good_actions": [
    "Followed stop loss rules consistently",
    "Good patience on AAPL entry"
  ],
  "bad_actions": [
    "Sold TSLA too early - missed 5% gain",
    "Rapid clicking detected on sell button"
  ],
  "neutral_actions": [
    "Consider using wider stop losses",
    "Monitor position sizing on volatile stocks"
  ],
  "overall_score": 7.5
}}
"""
        
        # Generate analysis with Gemini
        try:
            if video_file:
                # Use video + prompt
                response = self.client.models.generate_content(
                    model='gemini-2.0-flash-exp',
                    contents=[
                        "Analyze this trading session video and events.",
                        video_file,
                        prompt
                    ]
                )
            else:
                # Use prompt only
                response = self.client.models.generate_content(
                    model='gemini-2.0-flash-exp',
                    contents=prompt
                )
            
            # Parse JSON response
            text = response.text
            print(f"[Gemini] Raw response: {text[:200]}...")
            
            # Extract JSON from markdown code blocks if present
            if '```json' in text:
                text = text.split('```json')[1].split('```')[0]
            elif '```' in text:
                text = text.split('```')[1].split('```')[0]
            
            analysis = json.loads(text.strip())
            
            print("[Gemini] Analysis complete")
            print(f"[Gemini] Score: {analysis.get('overall_score')}/10")
            
            # Clean up uploaded file
            if video_file:
                try:
                    self.client.files.delete(name=video_file.name)
                    print("[Gemini] Video file deleted")
                except:
                    pass
            
            return analysis
            
        except Exception as e:
            print(f"[Gemini] Analysis failed: {e}")
            import traceback
            traceback.print_exc()
            # Return fallback summary
            return self._fallback_summary(events)
    
    def _summarize_events(self, events: List[Dict[str, Any]]) -> str:
        """Create text summary of events"""
        if not events:
            return "No events recorded"
        
        summary = []
        for i, event in enumerate(events[:50]):  # Limit to 50 events
            timestamp = event.get('timestamp', 0)
            event_type = event.get('type', 'unknown')
            message = event.get('message', '')
            summary.append(f"{i+1}. [{event_type}] {message}")
        
        if len(events) > 50:
            summary.append(f"... and {len(events) - 50} more events")
        
        return "\n".join(summary)
    
    def _fallback_summary(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate basic summary without Gemini"""
        
        # Count event types
        warnings = sum(1 for e in events if e.get('type') in ['warning', 'critical_warning'])
        guidance = sum(1 for e in events if e.get('type') == 'guidance')
        
        good_actions = []
        bad_actions = []
        neutral_actions = []
        
        if warnings == 0:
            good_actions.append("No critical warnings - good discipline")
        elif warnings < 3:
            neutral_actions.append(f"Received {warnings} warnings - stay focused")
        else:
            bad_actions.append(f"Received {warnings} warnings - review your rules")
        
        if guidance > 5:
            good_actions.append("Actively engaged with AI guidance")
        
        score = max(5.0, 10.0 - (warnings * 0.5))
        
        return {
            "duration_minutes": 0,
            "total_events": len(events),
            "good_actions": good_actions if good_actions else ["Session completed"],
            "bad_actions": bad_actions if bad_actions else [],
            "neutral_actions": neutral_actions if neutral_actions else ["Keep practicing"],
            "overall_score": round(score, 1)
        }

# Global analyzer instance
try:
    analyzer = SessionAnalyzer() if GEMINI_API_KEY else None
except Exception as e:
    print(f"[Gemini] Failed to initialize: {e}")
    analyzer = None

def analyze_session(video_path: str, events: List[Dict[str, Any]], session_id: str) -> Dict[str, Any]:
    """Analyze a trading session"""
    if analyzer:
        return analyzer.analyze_session(video_path, events, session_id)
    else:
        print("[Gemini] API key not configured, using fallback")
        # Create temporary instance for fallback
        temp = SessionAnalyzer.__new__(SessionAnalyzer)
        return temp._fallback_summary(events)
