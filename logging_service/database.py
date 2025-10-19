"""
Database Module - SQLite operations for sessions and trades
Handles all database queries for logging service
"""

import sqlite3
import uuid
from datetime import datetime
from typing import List, Optional, Dict
import json


class LoggingDatabase:
    """SQLite database manager for sessions and trades"""
    
    def __init__(self, db_path: str = "sessions.db"):
        """Initialize database connection and create tables if needed"""
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection with row factory"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def init_database(self):
        """Create tables if they don't exist"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Create sessions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                start_ts TIMESTAMP NOT NULL,
                end_ts TIMESTAMP,
                duration_minutes INTEGER,
                tickers_watched TEXT,
                trades_executed TEXT,
                recommendations_given INTEGER DEFAULT 0,
                recommendations_followed INTEGER DEFAULT 0,
                total_pnl REAL,
                rating INTEGER,
                summary_text TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create trades table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                trade_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                ticker TEXT NOT NULL,
                action TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                price REAL NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                detection_method TEXT DEFAULT 'manual',
                followed_recommendation BOOLEAN,
                notes TEXT,
                FOREIGN KEY (session_id) REFERENCES sessions(session_id)
            )
        """)
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_user 
            ON sessions(user_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_start 
            ON sessions(start_ts DESC)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_session 
            ON trades(session_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_ticker 
            ON trades(ticker)
        """)
        
        conn.commit()
        conn.close()
    
    # ========== Session Operations ==========
    
    def create_session(self, user_id: str = "dev", tickers_watched: List[str] = None, notes: str = None) -> Dict:
        """Create a new trading session"""
        session_id = f"session_{uuid.uuid4().hex[:12]}"
        start_ts = datetime.utcnow().isoformat() + "Z"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO sessions 
            (session_id, user_id, start_ts, tickers_watched, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, user_id, start_ts, json.dumps(tickers_watched or []), notes))
        
        conn.commit()
        conn.close()
        
        return self.get_session(session_id)
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            session = dict(row)
            # Parse JSON fields
            tickers_raw = session.get('tickers_watched')
            session['tickers_watched'] = json.loads(tickers_raw) if tickers_raw else []
            
            trades_raw = session.get('trades_executed')
            session['trades_executed'] = json.loads(trades_raw) if trades_raw else []
            return session
        return None
    
    def end_session(self, session_id: str, **kwargs) -> Optional[Dict]:
        """End a session and update its data"""
        session = self.get_session(session_id)
        if not session:
            return None
        
        end_ts = datetime.utcnow().isoformat() + "Z"
        
        # Calculate duration if we have start time
        start_ts = session.get('start_ts')
        duration_minutes = None
        if start_ts:
            try:
                start_dt = datetime.fromisoformat(start_ts.replace('Z', ''))
                end_dt = datetime.fromisoformat(end_ts.replace('Z', ''))
                duration_minutes = int((end_dt - start_dt).total_seconds() / 60)
            except:
                pass
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Build update query
        updates = ["end_ts = ?", "duration_minutes = ?"]
        values = [end_ts, duration_minutes]
        
        for key, value in kwargs.items():
            if key in ['trades_executed', 'tickers_watched']:
                updates.append(f"{key} = ?")
                values.append(json.dumps(value))
            elif key in ['total_pnl', 'rating', 'summary_text', 'notes', 'recommendations_given', 'recommendations_followed']:
                updates.append(f"{key} = ?")
                values.append(value)
        
        query = f"UPDATE sessions SET {', '.join(updates)} WHERE session_id = ?"
        values.append(session_id)
        
        cursor.execute(query, values)
        conn.commit()
        conn.close()
        
        return self.get_session(session_id)
    
    def update_session(self, session_id: str, **kwargs) -> Optional[Dict]:
        """Update session data"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in ['trades_executed', 'tickers_watched']:
                updates.append(f"{key} = ?")
                values.append(json.dumps(value))
            elif value is not None:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if updates:
            query = f"UPDATE sessions SET {', '.join(updates)} WHERE session_id = ?"
            values.append(session_id)
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
        return self.get_session(session_id)
    
    def get_sessions(
        self,
        user_id: Optional[str] = None,
        limit: int = 30,
        offset: int = 0
    ) -> List[Dict]:
        """Get sessions, optionally filtered by user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute("""
                SELECT * FROM sessions 
                WHERE user_id = ?
                ORDER BY start_ts DESC
                LIMIT ? OFFSET ?
            """, (user_id, limit, offset))
        else:
            cursor.execute("""
                SELECT * FROM sessions 
                ORDER BY start_ts DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))
        
        rows = cursor.fetchall()
        conn.close()
        
        sessions = []
        for row in rows:
            session = dict(row)
            tickers_raw = session.get('tickers_watched')
            session['tickers_watched'] = json.loads(tickers_raw) if tickers_raw else []
            
            trades_raw = session.get('trades_executed')
            session['trades_executed'] = json.loads(trades_raw) if trades_raw else []
            sessions.append(session)
        
        return sessions
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session and all its trades"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Delete trades first
        cursor.execute("DELETE FROM trades WHERE session_id = ?", (session_id,))
        
        # Delete session
        cursor.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))
        
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted
    
    # ========== Trade Operations ==========
    
    def create_trade(
        self,
        session_id: str,
        ticker: str,
        action: str,
        quantity: int,
        price: float,
        timestamp: str = None,
        **kwargs
    ) -> Dict:
        """Create a new trade record"""
        trade_id = f"trade_{uuid.uuid4().hex[:12]}"
        if not timestamp:
            timestamp = datetime.utcnow().isoformat() + "Z"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO trades 
            (trade_id, session_id, ticker, action, quantity, price, timestamp, detection_method, followed_recommendation, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade_id, session_id, ticker, action, quantity, price, timestamp,
            kwargs.get('detection_method', 'manual'),
            kwargs.get('followed_recommendation'),
            kwargs.get('notes')
        ))
        
        conn.commit()
        conn.close()
        
        return self.get_trade(trade_id)
    
    def get_trade(self, trade_id: str) -> Optional[Dict]:
        """Get trade by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM trades WHERE trade_id = ?", (trade_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def get_session_trades(self, session_id: str) -> List[Dict]:
        """Get all trades for a session"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM trades 
            WHERE session_id = ?
            ORDER BY timestamp ASC
        """, (session_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_stats(self, user_id: Optional[str] = None) -> Dict:
        """Get statistics about sessions and trades"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_sessions,
                    AVG(duration_minutes) as avg_duration,
                    SUM(recommendations_given) as total_recommendations,
                    SUM(recommendations_followed) as total_followed,
                    AVG(total_pnl) as avg_pnl,
                    AVG(rating) as avg_rating
                FROM sessions
                WHERE user_id = ?
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_sessions,
                    AVG(duration_minutes) as avg_duration,
                    SUM(recommendations_given) as total_recommendations,
                    SUM(recommendations_followed) as total_followed,
                    AVG(total_pnl) as avg_pnl,
                    AVG(rating) as avg_rating
                FROM sessions
            """)
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return {}


# Command-line testing
if __name__ == "__main__":
    print("Testing Logging Database")
    print("=" * 60)
    
    # Initialize database
    db = LoggingDatabase("test_sessions.db")
    
    # Test 1: Create session
    print("\n1. Creating session...")
    session = db.create_session(
        user_id="test_user",
        tickers_watched=["AAPL", "TSLA"],
        notes="Test session"
    )
    session_id = session['session_id']
    print(f"✓ Created session: {session_id}")
    
    # Test 2: Add trades
    print("\n2. Adding trades...")
    trade1 = db.create_trade(
        session_id=session_id,
        ticker="AAPL",
        action="buy",
        quantity=10,
        price=174.35,
        detection_method="screen",
        followed_recommendation=True
    )
    trade2 = db.create_trade(
        session_id=session_id,
        ticker="AAPL",
        action="sell",
        quantity=5,
        price=177.50,
        detection_method="manual",
        followed_recommendation=False
    )
    print(f"✓ Added 2 trades")
    
    # Test 3: Get session trades
    print("\n3. Getting session trades...")
    trades = db.get_session_trades(session_id)
    for trade in trades:
        print(f"  - {trade['action'].upper()} {trade['quantity']} {trade['ticker']} @ ${trade['price']}")
    
    # Test 4: End session
    print("\n4. Ending session...")
    session = db.end_session(
        session_id,
        total_pnl=17.00,
        rating=4,
        recommendations_given=5,
        recommendations_followed=3,
        summary_text="Good session, practiced patience"
    )
    print(f"✓ Session ended")
    print(f"  Duration: {session['duration_minutes']} minutes")
    print(f"  P&L: ${session['total_pnl']}")
    print(f"  Rating: {session['rating']}/5 stars")
    
    # Test 5: Get sessions
    print("\n5. Getting all sessions...")
    sessions = db.get_sessions(user_id="test_user", limit=10)
    print(f"✓ Found {len(sessions)} sessions")
    
    # Test 6: Get stats
    print("\n6. Getting statistics...")
    stats = db.get_stats(user_id="test_user")
    print(f"✓ Stats:")
    print(f"  Total sessions: {stats['total_sessions']}")
    print(f"  Avg duration: {stats['avg_duration']:.1f} minutes")
    print(f"  Avg P&L: ${stats['avg_pnl']:.2f}")
    print(f"  Avg rating: {stats['avg_rating']:.1f}/5")
    
    # Test 7: Delete session
    print("\n7. Deleting session...")
    deleted = db.delete_session(session_id)
    print(f"✓ Session deleted: {deleted}")
    
    print("\n" + "=" * 60)
    print("All database tests passed!")
    
    # Cleanup
    import os
    os.remove("test_sessions.db")
    print("✓ Test database cleaned up")

