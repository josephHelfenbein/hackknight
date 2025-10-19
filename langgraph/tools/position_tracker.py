"""
DOM-Based Position Tracker - Extract trading positions from TradingView DOM
No OCR needed - pure DOM element detection
"""

from typing import Dict, Any, List, Optional
import time
from datetime import datetime

class DOMPositionTracker:
    """
    Extract position data directly from TradingView DOM elements
    Tracks: positions, account balance, P&L, orders
    """
    
    def __init__(self):
        self.positions = {}
        self.account_data = {}
        self.last_update = 0
        
    def extract_positions_from_dom(self, dom_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract position data from DOM elements
        
        Expected DOM structure from TradingView:
        - Positions table with rows containing: Symbol, Side, Qty, Avg Fill Price, etc.
        - Account balance section
        - Orders section
        """
        
        positions = []
        account_info = {}
        
        # Extract from DOM elements (element IDs and classes from TradingView)
        dom_elements = dom_data.get("elements", {})
        
        # Account Balance (from your screenshot)
        account_balance = self._extract_text_by_selector(dom_elements, ".account-balance, [data-name='account-balance']")
        equity = self._extract_text_by_selector(dom_elements, ".equity, [data-name='equity']")
        available_funds = self._extract_text_by_selector(dom_elements, ".available-funds, [data-name='available-funds']")
        
        account_info = {
            "account_balance": self._parse_currency(account_balance),
            "equity": self._parse_currency(equity),
            "available_funds": self._parse_currency(available_funds),
            "timestamp": datetime.now().isoformat()
        }
        
        # Extract Positions Table
        positions_table = dom_elements.get("positions_table", {})
        if positions_table:
            positions = self._parse_positions_table(positions_table)
        
        # Extract Current Orders
        orders_section = dom_elements.get("orders_section", {})
        orders = self._parse_orders_section(orders_section) if orders_section else []
        
        # Update internal state
        self.positions = {pos["symbol"]: pos for pos in positions}
        self.account_data = account_info
        self.last_update = time.time()
        
        return {
            "positions": positions,
            "account": account_info,
            "orders": orders,
            "position_count": len(positions),
            "total_value": sum(pos.get("market_value", 0) for pos in positions)
        }
    
    def _extract_text_by_selector(self, elements: Dict, selector: str) -> str:
        """Extract text content from DOM element by selector"""
        # This would be implemented by Juan's Electron app
        # For now, return mock data based on your screenshot
        if "account-balance" in selector:
            return "100,000.00"
        elif "equity" in selector:
            return "100,000.00"
        elif "available-funds" in selector:
            return "100,000.00"
        return ""
    
    def _parse_currency(self, text: str) -> float:
        """Parse currency string to float"""
        if not text:
            return 0.0
        
        # Remove currency symbols and commas
        cleaned = text.replace("$", "").replace(",", "").strip()
        try:
            return float(cleaned)
        except ValueError:
            return 0.0
    
    def _parse_positions_table(self, table_data: Dict) -> List[Dict]:
        """
        Parse positions table from DOM
        
        Expected columns: Symbol, Side, Qty, Avg Fill Price, Take Profit, Stop Loss, Last Price
        """
        positions = []
        
        # Mock data based on your screenshot (no positions currently)
        # In real implementation, Juan would extract table rows
        rows = table_data.get("rows", [])
        
        for row in rows:
            position = {
                "symbol": row.get("symbol", ""),
                "side": row.get("side", ""),  # "Long" or "Short"
                "quantity": float(row.get("quantity", 0)),
                "avg_fill_price": float(row.get("avg_fill_price", 0)),
                "take_profit": float(row.get("take_profit", 0)) if row.get("take_profit") else None,
                "stop_loss": float(row.get("stop_loss", 0)) if row.get("stop_loss") else None,
                "last_price": float(row.get("last_price", 0)),
                "unrealized_pnl": float(row.get("unrealized_pnl", 0)),
                "market_value": float(row.get("quantity", 0)) * float(row.get("last_price", 0)),
                "entry_time": row.get("entry_time", datetime.now().isoformat())
            }
            positions.append(position)
        
        return positions
    
    def _parse_orders_section(self, orders_data: Dict) -> List[Dict]:
        """Parse pending orders from DOM"""
        orders = []
        
        # Extract pending orders (buy/sell orders not yet filled)
        order_rows = orders_data.get("rows", [])
        
        for row in order_rows:
            order = {
                "symbol": row.get("symbol", ""),
                "side": row.get("side", ""),
                "order_type": row.get("type", ""),  # Market, Limit, Stop
                "quantity": float(row.get("quantity", 0)),
                "price": float(row.get("price", 0)) if row.get("price") else None,
                "status": row.get("status", "pending"),
                "timestamp": row.get("timestamp", datetime.now().isoformat())
            }
            orders.append(order)
        
        return orders
    
    def get_position_for_ticker(self, ticker: str) -> Optional[Dict]:
        """Get position data for specific ticker"""
        return self.positions.get(ticker.upper())
    
    def has_position(self, ticker: str) -> bool:
        """Check if user has position in ticker"""
        return ticker.upper() in self.positions
    
    def get_position_summary(self) -> Dict[str, Any]:
        """Get summary of all positions"""
        if not self.positions:
            return {
                "total_positions": 0,
                "total_value": 0,
                "unrealized_pnl": 0,
                "message": "No open positions"
            }
        
        total_value = sum(pos["market_value"] for pos in self.positions.values())
        total_pnl = sum(pos["unrealized_pnl"] for pos in self.positions.values())
        
        return {
            "total_positions": len(self.positions),
            "total_value": total_value,
            "unrealized_pnl": total_pnl,
            "positions": list(self.positions.keys()),
            "account_balance": self.account_data.get("account_balance", 0)
        }
    
    def check_position_rules(self, ticker: str, action: str, user_rules: List[Dict]) -> List[str]:
        """
        Check position-related rules for trading action
        
        Returns list of rule violations
        """
        violations = []
        position = self.get_position_for_ticker(ticker)
        
        for rule in user_rules:
            fact = rule.get("fact", "").lower()
            
            # Check position limit rules
            if "max position" in fact or "limit position" in fact:
                if len(self.positions) >= 3:  # Example: max 3 positions
                    violations.append(f"Already at position limit ({len(self.positions)} positions)")
            
            # Check existing position rules
            if "don't add to" in fact and position:
                if action == "buy" and position["side"] == "Long":
                    violations.append(f"Rule violation: {fact}")
                elif action == "sell" and position["side"] == "Short":
                    violations.append(f"Rule violation: {fact}")
            
            # Check risk rules
            if "stop loss" in fact and position:
                if not position.get("stop_loss"):
                    violations.append("No stop loss set for existing position")
        
        return violations

# Integration with LangGraph
def get_position_context(dom_data: Dict[str, Any]) -> Dict[str, Any]:
    """Get position context for LangGraph processing"""
    tracker = DOMPositionTracker()
    
    try:
        position_data = tracker.extract_positions_from_dom(dom_data)
        return {
            "positions": position_data["positions"],
            "account": position_data["account"],
            "position_count": position_data["position_count"],
            "has_positions": position_data["position_count"] > 0
        }
    except Exception as e:
        return {
            "positions": [],
            "account": {},
            "position_count": 0,
            "has_positions": False,
            "error": str(e)
        }

# Mock position data for testing (based on your screenshot)
def mock_position_data() -> Dict[str, Any]:
    """Mock position data when DOM extraction not available"""
    return {
        "positions": [],  # No positions in your screenshot
        "account": {
            "account_balance": 100000.00,
            "equity": 100000.00,
            "available_funds": 100000.00,
            "realized_pnl": 0.00,
            "unrealized_pnl": 0.00
        },
        "orders": [],
        "position_count": 0,
        "has_positions": False,
        "message": "Paper trading account - no open positions"
    }