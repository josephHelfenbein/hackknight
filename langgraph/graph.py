"""
LangGraph state graph for Trading Overlay Assistant
"""
from typing import TypedDict, List, Dict, Any, Optional
# Custom LangGraph implementation for trading assistant
class StateGraph:
    def __init__(self, state_type):
        self.nodes = {}
        self.edges = []
        self.conditional_edges = []
        self.entry_point = None
        self.state_type = state_type
        
    def add_node(self, name, func):
        self.nodes[name] = func
        
    def add_edge(self, from_node, to_node):
        self.edges.append((from_node, to_node))
        
    def add_conditional_edges(self, from_node, condition, mapping):
        self.conditional_edges.append((from_node, condition, mapping))
        
    def set_entry_point(self, node):
        self.entry_point = node
        
    def compile(self):
        return CompiledTradingGraph(self)

class CompiledTradingGraph:
    def __init__(self, graph):
        self.graph = graph
        
    async def ainvoke(self, state):
        """Execute the trading assistant pipeline"""
        from .nodes.message_generator import generate_contextual_message_node
        
        current_state = state
        current_node = self.graph.entry_point
        
        # Execute pipeline in order up to execute_tools
        node_sequence = [
            "fetch_context",
            "classify_context", 
            "check_memory",
            "assess_safety",
            "decide_tools",
            "execute_tools"
        ]
        
        for node_name in node_sequence:
            if node_name in self.graph.nodes:
                try:
                    # Handle async nodes
                    if node_name == "execute_tools":
                        current_state = await self.graph.nodes[node_name](current_state)
                    else:
                        current_state = self.graph.nodes[node_name](current_state)
                except Exception as e:
                    print(f"Error in node {node_name}: {e}")
                    # Continue with error handling
                    current_state["error"] = str(e)
        
        # After execute_tools, use conditional routing
        next_node = should_use_llm(current_state)
        
        if next_node == "llm_reasoning":
            current_state = await llm_reasoning_node(current_state)
        else:  # "generate_message"
            current_state = generate_contextual_message_node(current_state)
        
        return current_state

END = "__end__"
try:
    from langchain_ollama import OllamaLLM
except ImportError:
    # Fallback when langchain not installed
    class OllamaLLM:
        def __init__(self, **kwargs):
            self.config = kwargs
            print("Warning: LangChain not installed. Using mock LLM.")
        
        def invoke(self, prompt):
            # Mock LLM response for testing
            return '{"short_advice": "Mock response", "message_type": "info", "confidence": 0.8, "show_overlay": true}'
import json
import time
from .tools.tool_wrapper import (
    call_scene_tool, call_market_tool, call_websearch_tool, call_profile_tool,
    mock_scene_data, mock_market_data, mock_profile_data
)
from .prompts import CONTEXT_PROMPTS

# Enhanced agent state for cursor-aware intelligence
class TradingAssistantState(TypedDict):
    # Context inputs
    cursor_context: Dict[str, Any]      # Position, hover duration, target element
    dom_context: Dict[str, Any]          # Ticker, price, chart data from DOM
    market_context: Dict[str, Any]      # Real-time market data and indicators
    
    # User data
    user_preferences: Dict[str, Any]    # All user settings and preferences
    user_memory: List[Dict]             # User-stated rules and learned behaviors
    current_positions: List[Dict]       # Active trading positions
    
    # Analysis results
    context_classification: str         # sell_hover, ticker_hover, new_chart, etc.
    applicable_rules: List[Dict]        # Relevant memory rules for current context
    safety_assessment: Dict[str, Any]   # Risk evaluation results
    tool_decisions: List[str]           # Which tools to call
    
    # Outputs
    message_content: Dict[str, Any]     # Generated message for overlay
    tool_results: Dict[str, Any]        # Results from called tools
    learning_updates: List[Dict]        # Updates to user memory/preferences
    
    # System
    use_mocks: bool
    processing_start_time: float

# Initialize Ollama model
def get_llm():
    try:
        # Try faster models in order of preference
        models_to_try = [
            "qwen2.5:7b",    # Faster than 14b
            "qwen2.5:3b",    # Even faster
            "phi3:mini",     # Very fast 3.8B model
            "qwen2.5:14b"    # Fallback to original
        ]
        
        for model in models_to_try:
            try:
                llm = OllamaLLM(
                    model=model,
                    base_url="http://localhost:11434",
                    temperature=0.1,      # Lower for faster, more focused responses
                    num_ctx=512,          # Smaller context for speed
                    top_p=0.8,           # More focused
                    repeat_penalty=1.0,   # No penalty for speed
                    num_predict=100,      # Fewer tokens for speed
                    timeout=2.0           # Much shorter timeout - fail fast
                )
                # Test if model works
                test_response = llm.invoke("Test")
                if test_response:
                    print(f"Using LLM model: {model}")
                    return llm
            except Exception as e:
                print(f"Model {model} failed: {e}")
                continue
        
        print("No LLM models available - using mock responses")
        return None
    except Exception:
        return None

llm = get_llm()

def fetch_context_node(state: TradingAssistantState) -> TradingAssistantState:
    """Fetch market data and user preferences (cursor/OCR data comes from Juan/Joe)"""
    dom_context = state.get("dom_context", {})
    ticker = dom_context.get("ticker", "AAPL")
    
    # CRITICAL FIX: Don't overwrite user_memory if already provided
    existing_user_memory = state.get("user_memory", [])
    existing_user_preferences = state.get("user_preferences", {})
    
    if state.get("use_mocks", True):
        # Use mock data for testing
        market_context = mock_market_data(ticker)
        # Only use mock memory if not already provided
        user_memory = existing_user_memory if existing_user_memory else mock_profile_data().get("memory_items", [])
        user_preferences = existing_user_preferences if existing_user_preferences else {
            "educational_mode": False,
            "ticker_hover_news": True,
            "auto_chart_analysis": True,
            "position_tracking": True,
            "message_duration": 3
        }
    else:
        # Call real services - cursor/DOM data already provided by Juan/Joe
        # Note: These should be called from execute_tools_node instead
        market_context = mock_market_data(ticker)  # Fallback to mock for now
        profile_data = mock_profile_data()
        user_memory = existing_user_memory if existing_user_memory else profile_data.get("memory_items", [])
        user_preferences = existing_user_preferences if existing_user_preferences else profile_data.get("preferences", {})
    
    return {
        **state,
        "market_context": market_context,
        "user_memory": user_memory,
        "user_preferences": user_preferences,
        "current_positions": []  # TODO: Implement position tracking
    }

def should_use_llm(state: TradingAssistantState) -> str:
    """FAST TEMPLATES ONLY - LLM reserved for Ask Rezon chat only"""
    
    # === ALWAYS USE TEMPLATES FOR ALL INTERACTIONS ===
    # This ensures instant responses for all hovers, clicks, and interactions
    # LLM is ONLY used for explicit "Ask Rezon" chat queries
    
    return "generate_message"

async def llm_reasoning_node(state: TradingAssistantState) -> TradingAssistantState:
    """Use LLM for complex reasoning when templates aren't sufficient"""
    from .prompts import CONTEXT_PROMPTS, SYSTEM_PROMPT
    
    context_type = state.get("context_classification", "")
    
    if llm is None:
        # Fallback to template-based message
        from .nodes.message_generator import generate_contextual_message_node
        return generate_contextual_message_node(state)
    
    try:
        # Use context-specific prompt
        if context_type in CONTEXT_PROMPTS:
            prompt_template = CONTEXT_PROMPTS[context_type]
            user_prefs = state.get("user_preferences", {})
            prompt = prompt_template.format(
                context=json.dumps(state.get("dom_context", {})),
                rules=json.dumps(state.get("applicable_rules", [])),
                safety=json.dumps(state.get("safety_assessment", {})),
                ticker=state.get("dom_context", {}).get("ticker", ""),
                educational_mode=user_prefs.get("educational_mode", False),
                market_data=json.dumps(state.get("tool_results", {}).get("market_data", {})),
                auto_analysis=user_prefs.get("auto_chart_analysis", True),
                news=json.dumps(state.get("tool_results", {}).get("web_search", {})),
                # NEW: Pass trading strategy text to LLM
                trading_strategy=user_prefs.get("trading_strategy", ""),
                personal_rules=user_prefs.get("personal_rules", ""),
                common_mistakes=user_prefs.get("common_mistakes", "")
            )
        else:
            # Use general system prompt
            prompt = SYSTEM_PROMPT.format(
                context=json.dumps({
                    "cursor": state.get("cursor_context", {}),
                    "dom": state.get("dom_context", {}),
                    "market": state.get("market_context", {})
                }),
                memory=json.dumps(state.get("applicable_rules", [])),
                safety=json.dumps(state.get("safety_assessment", {}))
            )
        
        # Call LLM
        response = llm.invoke(prompt)
        
        try:
            # CRITICAL FIX: Better JSON extraction and validation
            cleaned_response = response.strip()
            
            # Remove markdown code blocks
            if cleaned_response.startswith('```json'):
                cleaned_response = cleaned_response[7:].strip()
                if cleaned_response.endswith('```'):
                    cleaned_response = cleaned_response[:-3].strip()
            elif cleaned_response.startswith('```'):
                cleaned_response = cleaned_response[3:].strip()
                if cleaned_response.endswith('```'):
                    cleaned_response = cleaned_response[:-3].strip()
            
            # Find JSON object in response
            start_idx = cleaned_response.find('{')
            end_idx = cleaned_response.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = cleaned_response[start_idx:end_idx]
                message_content = json.loads(json_str)
                
                # Validate required fields
                if "short_advice" not in message_content:
                    raise ValueError("Missing short_advice field")
                if "message_type" not in message_content:
                    message_content["message_type"] = "info"
                if "show_overlay" not in message_content:
                    message_content["show_overlay"] = True
                if "confidence" not in message_content:
                    message_content["confidence"] = 0.7
                    
            else:
                raise json.JSONDecodeError("No JSON found", cleaned_response, 0)
                
        except json.JSONDecodeError:
            # Fallback if LLM doesn't return valid JSON
            message_content = {
                "short_advice": "Analysis in progress",
                "message_type": "info",
                "confidence": 0.5,
                "show_overlay": True
            }
        
    except Exception as e:
        # Fallback to template-based message on any error
        from .nodes.message_generator import generate_contextual_message_node
        return generate_contextual_message_node(state)
    
    return {
        **state,
        "message_content": message_content
    }

# Import the new node functions
from .nodes.context_classifier import classify_context_node
from .nodes.memory_engine import check_memory_rules_node
from .nodes.safety_checker import assess_safety_node
from .nodes.tool_orchestrator import decide_tool_calls_node, execute_tools_node
from .nodes.message_generator import generate_contextual_message_node

# Build the enhanced cursor-aware graph
def create_trading_assistant_graph():
    workflow = StateGraph(TradingAssistantState)
    
    # Add all nodes
    workflow.add_node("fetch_context", fetch_context_node)
    workflow.add_node("classify_context", classify_context_node)
    workflow.add_node("check_memory", check_memory_rules_node)
    workflow.add_node("assess_safety", assess_safety_node)
    workflow.add_node("decide_tools", decide_tool_calls_node)
    workflow.add_node("execute_tools", execute_tools_node)
    workflow.add_node("generate_message", generate_contextual_message_node)
    workflow.add_node("llm_reasoning", llm_reasoning_node)
    
    # Set entry point
    workflow.set_entry_point("fetch_context")
    
    # Linear flow for speed
    workflow.add_edge("fetch_context", "classify_context")
    workflow.add_edge("classify_context", "check_memory")
    workflow.add_edge("check_memory", "assess_safety")
    workflow.add_edge("assess_safety", "decide_tools")
    workflow.add_edge("decide_tools", "execute_tools")
    
    # Conditional: use LLM or templates
    workflow.add_conditional_edges(
        "execute_tools",
        should_use_llm,
        {
            "generate_message": "generate_message",
            "llm_reasoning": "llm_reasoning"
        }
    )
    
    # End points
    workflow.add_edge("generate_message", END)
    workflow.add_edge("llm_reasoning", END)
    
    return workflow.compile()

# Create the compiled agent
agent = create_trading_assistant_graph()
