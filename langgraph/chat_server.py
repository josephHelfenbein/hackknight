"""
Chat Server for Ask Rezon functionality and background LLM analysis
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import asyncio
import json
import sys
import os
import time
import aiohttp
from dotenv import load_dotenv
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langgraph.graph import agent, llm
from langgraph.user_preferences import get_user_preferences

# Load environment variables
load_dotenv()

# ElevenLabs configuration
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY')
ELEVENLABS_VOICE_ID = os.getenv('ELEVENLABS_VOICE_ID', '21m00Tcm4TlvDq8ikWAM')
ELEVENLABS_MODEL_ID = os.getenv('ELEVENLABS_MODEL_ID', 'eleven_turbo_v2')
ELEVENLABS_STABILITY = float(os.getenv('ELEVENLABS_STABILITY', '0.5'))
ELEVENLABS_SIMILARITY_BOOST = float(os.getenv('ELEVENLABS_SIMILARITY_BOOST', '0.8'))
ELEVENLABS_STYLE = float(os.getenv('ELEVENLABS_STYLE', '0.0'))
ELEVENLABS_USE_SPEAKER_BOOST = os.getenv('ELEVENLABS_USE_SPEAKER_BOOST', 'true').lower() == 'true'

app = FastAPI()

# CRITICAL: Trading action memory for context
trading_memory = []
MAX_MEMORY_ITEMS = 50  # Keep last 50 trading actions

class ChatMessage(BaseModel):
    sender: str
    content: str
    timestamp: int

class TradingMemoryRequest(BaseModel):
    action: str
    ticker: str
    timestamp: int

class AskRezonRequest(BaseModel):
    question: str
    trading_preferences: str
    chat_history: List[ChatMessage]
    timestamp: int

class BackgroundAnalysisRequest(BaseModel):
    ticker: str
    market_data: Optional[Dict[str, Any]] = None
    sentiment_data: Optional[Dict[str, Any]] = None
    trading_preferences: str
    background_analysis: bool = True
    action_context: Optional[str] = None  # For buy/sell button hovers
    timestamp: int

@app.post("/ask-rezon")
async def ask_rezon(request: AskRezonRequest):
    """Handle direct questions to Rezon using LLM"""
    try:
        # Build context for LLM
        context = {
            "question": request.question,
            "trading_preferences": request.trading_preferences,
            "chat_history": [msg.dict() for msg in request.chat_history],
            "timestamp": request.timestamp,
            "context_classification": "chat_query",
            "use_mocks": False
        }
        
        # Get user preferences
        user_prefs = get_user_preferences()
        
        if llm is None:
            return {
                "answer": "I'm sorry, but the LLM service is not available right now. Please check that Ollama is running.",
                "confidence": 0.0
            }
        
        # Use chat-specific prompt
        chat_prompt = f"""You are Rezon, an AI trading companion. The user is asking you a direct question.

User's Trading Preferences: {request.trading_preferences}

Recent Chat History:
{json.dumps([msg.dict() for msg in request.chat_history[-5:]], indent=2)}

User's Question: {request.question}

Provide a helpful, personalized response based on their trading preferences and question. Be conversational but informative. If they ask about specific stocks, provide analysis. If they ask for advice, consider their stated preferences and risk tolerance.

Respond in plain text (not JSON) with a helpful answer:"""

        try:
            response = llm.invoke(chat_prompt)
            
            # Clean up response
            answer = response.strip()
            
            # Remove any JSON formatting if LLM added it
            if answer.startswith('{') and answer.endswith('}'):
                try:
                    parsed = json.loads(answer)
                    answer = parsed.get('answer', answer)
                except:
                    pass
            
            return {
                "answer": answer,
                "confidence": 0.8,
                "timestamp": request.timestamp
            }
            
        except Exception as e:
            print(f"LLM Error: {e}")
            return {
                "answer": "I encountered an issue processing your question. Please try rephrasing it or check if the LLM service is running.",
                "confidence": 0.0
            }
            
    except Exception as e:
        print(f"Ask Rezon Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/add-trading-memory")
async def add_trading_memory(request: TradingMemoryRequest):
    """Add trading action to memory for context in future LLM calls"""
    global trading_memory
    
    try:
        # Create memory entry
        memory_entry = {
            "action": request.action,
            "ticker": request.ticker,
            "timestamp": request.timestamp
        }
        
        # Add to memory
        trading_memory.append(memory_entry)
        
        # Keep only last MAX_MEMORY_ITEMS
        if len(trading_memory) > MAX_MEMORY_ITEMS:
            trading_memory = trading_memory[-MAX_MEMORY_ITEMS:]
        
        print(f"📝 Added to trading memory: {request.action} for {request.ticker}")
        print(f"   Memory size: {len(trading_memory)} items")
        
        return {
            "success": True,
            "memory_size": len(trading_memory),
            "timestamp": request.timestamp
        }
        
    except Exception as e:
        print(f"Trading Memory Error: {e}")
        return {"success": False, "error": str(e)}

@app.get("/get-trading-memory")
async def get_trading_memory():
    """Get current trading memory for debugging"""
    return {
        "memory": trading_memory,
        "size": len(trading_memory),
        "timestamp": int(time.time() * 1000)
    }

@app.post("/background-analysis")
async def background_analysis(request: BackgroundAnalysisRequest):
    """Generate background LLM analysis for ticker switches with trading memory context"""
    try:
        # Skip if no LLM available
        if llm is None:
            return {"analysis": None}
        
        # Build analysis context
        market_info = ""
        if request.market_data:
            price = request.market_data.get('last', 0)
            change = request.market_data.get('change_pct', 0)
            market_info = f"Price: ${price:.2f} ({change:+.1f}%)"
        
        sentiment_info = ""
        if request.sentiment_data and request.sentiment_data.get('sentiment'):
            sentiment = request.sentiment_data['sentiment']
            signal = sentiment.get('trading_signal', 'neutral')
            sentiment_info = f"News sentiment: {signal}"
        
        # CRITICAL: Include trading memory context
        memory_context = ""
        if trading_memory:
            recent_memory = trading_memory[-10:]  # Last 10 actions
            memory_lines = []
            for mem in recent_memory:
                memory_lines.append(f"- {mem['action']} ({mem['ticker']})")
            memory_context = f"\nRecent Trading Actions:\n" + "\n".join(memory_lines)
        
        # Create background analysis prompt - handle buy/sell context
        if request.action_context:
            # This is a buy/sell button hover analysis
            analysis_prompt = f"""You are Rezon, providing analysis for a buy/sell decision on {request.ticker}.

User's Trading Preferences: {request.trading_preferences}

Current Data:
- Ticker: {request.ticker}
- {market_info}
- {sentiment_info}
- Context: {request.action_context}{memory_context}

Provide a focused analysis (2-3 sentences) about whether this action aligns with the user's trading preferences and current market conditions. Consider the price action, sentiment, their stated trading style, and their recent trading behavior.

Be specific and actionable. This will help them make an informed decision.

Response:"""
        else:
            # This is a regular ticker switch analysis
            analysis_prompt = f"""You are Rezon, analyzing {request.ticker} in the background for the user's chat history.

User's Trading Preferences: {request.trading_preferences}

Current Data:
- Ticker: {request.ticker}
- {market_info}
- {sentiment_info}{memory_context}

Provide a brief (1-2 sentences) background analysis of this ticker that would be useful for the user's chat history. Focus on what's notable about the current price action, sentiment, how it relates to their trading preferences, and their recent trading behavior.

Keep it concise and informative. This will be added to their chat history automatically.

Response:"""

        try:
            response = llm.invoke(analysis_prompt)
            analysis = response.strip()
            
            # Clean up response
            if analysis.startswith('{') and analysis.endswith('}'):
                try:
                    parsed = json.loads(analysis)
                    analysis = parsed.get('analysis', analysis)
                except:
                    pass
            
            return {
                "analysis": analysis,
                "ticker": request.ticker,
                "timestamp": request.timestamp
            }
            
        except Exception as e:
            print(f"Background LLM Error: {e}")
            return {"analysis": None}
            
    except Exception as e:
        print(f"Background Analysis Error: {e}")
        return {"analysis": None}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "llm_available": llm is not None,
        "timestamp": int(asyncio.get_event_loop().time() * 1000)
    }

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Rezon Chat Server...")
    print("   Chat endpoint: http://localhost:8001/ask-rezon")
    print("   Background analysis: http://localhost:8001/background-analysis")
    print("   Health check: http://localhost:8001/health")
    uvicorn.run(app, host="0.0.0.0", port=8001)
