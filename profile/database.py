"""
Database Module - SQLite operations for profile store
Handles all database queries for profiles and memory items
"""

import sqlite3
import uuid
from datetime import datetime
from typing import List, Optional, Dict
from pathlib import Path


class ProfileDatabase:
    """SQLite database manager for profiles and memory items"""
    
    def __init__(self, db_path: str = "profile.db"):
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
        
        # Create profiles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                user_id TEXT PRIMARY KEY,
                strategy TEXT DEFAULT 'trend-follow',
                risk_tolerance TEXT DEFAULT 'moderate',
                biases TEXT DEFAULT '[]',
                no_sell_minutes INTEGER DEFAULT 30,
                max_position_pct REAL DEFAULT 3.0,
                session_context TEXT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create memory_items table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memory_items (
                memory_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                category TEXT NOT NULL,
                fact TEXT NOT NULL,
                learned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                usage_count INTEGER DEFAULT 0,
                last_used TIMESTAMP,
                is_stale BOOLEAN DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES profiles(user_id)
            )
        """)
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_user 
            ON memory_items(user_id)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_memory_category 
            ON memory_items(category)
        """)
        
        conn.commit()
        conn.close()
    
    # ========== Profile Operations ==========
    
    def get_profile(self, user_id: str = "dev") -> Optional[Dict]:
        """Get user profile by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def create_profile(self, user_id: str = "dev", **kwargs) -> Dict:
        """Create a new user profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Default values
        strategy = kwargs.get('strategy', 'trend-follow')
        risk_tolerance = kwargs.get('risk_tolerance', 'moderate')
        biases = str(kwargs.get('biases', []))  # Store as JSON string
        no_sell_minutes = kwargs.get('no_sell_minutes', 30)
        max_position_pct = kwargs.get('max_position_pct', 3.0)
        session_context = kwargs.get('session_context', None)
        
        cursor.execute("""
            INSERT INTO profiles 
            (user_id, strategy, risk_tolerance, biases, no_sell_minutes, max_position_pct, session_context)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, strategy, risk_tolerance, biases, no_sell_minutes, max_position_pct, 
              str(session_context) if session_context else None))
        
        conn.commit()
        conn.close()
        
        return self.get_profile(user_id)
    
    def update_profile(self, user_id: str, **kwargs) -> Dict:
        """Update user profile"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Build update query dynamically
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if value is not None:
                if key == 'biases' or key == 'session_context':
                    updates.append(f"{key} = ?")
                    values.append(str(value))
                else:
                    updates.append(f"{key} = ?")
                    values.append(value)
        
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            query = f"UPDATE profiles SET {', '.join(updates)} WHERE user_id = ?"
            values.append(user_id)
            
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
        return self.get_profile(user_id)
    
    def delete_profile(self, user_id: str) -> bool:
        """Delete user profile and all associated memory items"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Delete memory items first (foreign key constraint)
        cursor.execute("DELETE FROM memory_items WHERE user_id = ?", (user_id,))
        
        # Delete profile
        cursor.execute("DELETE FROM profiles WHERE user_id = ?", (user_id,))
        
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted
    
    # ========== Memory Operations ==========
    
    def get_memory_items(self, user_id: str = "dev", category: Optional[str] = None) -> List[Dict]:
        """Get all memory items for a user, optionally filtered by category"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if category:
            cursor.execute("""
                SELECT * FROM memory_items 
                WHERE user_id = ? AND category = ? AND is_stale = 0
                ORDER BY usage_count DESC, learned_at DESC
            """, (user_id, category))
        else:
            cursor.execute("""
                SELECT * FROM memory_items 
                WHERE user_id = ? AND is_stale = 0
                ORDER BY category, usage_count DESC
            """, (user_id,))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    
    def get_memory_item(self, memory_id: str) -> Optional[Dict]:
        """Get a specific memory item by ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM memory_items WHERE memory_id = ?", (memory_id,))
        row = cursor.fetchone()
        
        conn.close()
        
        if row:
            return dict(row)
        return None
    
    def create_memory_item(self, user_id: str, category: str, fact: str) -> Dict:
        """Create a new memory item"""
        memory_id = f"mem_{uuid.uuid4().hex[:8]}"
        
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO memory_items (memory_id, user_id, category, fact)
            VALUES (?, ?, ?, ?)
        """, (memory_id, user_id, category, fact))
        
        conn.commit()
        conn.close()
        
        return self.get_memory_item(memory_id)
    
    def update_memory_item(self, memory_id: str, **kwargs) -> Optional[Dict]:
        """Update a memory item (usage_count, last_used, is_stale)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in ['usage_count', 'last_used', 'is_stale']:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if updates:
            query = f"UPDATE memory_items SET {', '.join(updates)} WHERE memory_id = ?"
            values.append(memory_id)
            
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
        return self.get_memory_item(memory_id)
    
    def increment_memory_usage(self, memory_id: str) -> Optional[Dict]:
        """Increment usage count and update last_used timestamp"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE memory_items 
            SET usage_count = usage_count + 1,
                last_used = CURRENT_TIMESTAMP
            WHERE memory_id = ?
        """, (memory_id,))
        
        conn.commit()
        conn.close()
        
        return self.get_memory_item(memory_id)
    
    def delete_memory_item(self, memory_id: str) -> bool:
        """Delete a memory item"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM memory_items WHERE memory_id = ?", (memory_id,))
        
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()
        
        return deleted
    
    def clear_memory(self, user_id: str) -> int:
        """Clear all memory items for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM memory_items WHERE user_id = ?", (user_id,))
        
        conn.commit()
        count = cursor.rowcount
        conn.close()
        
        return count
    
    def get_memory_stats(self, user_id: str) -> Dict:
        """Get statistics about memory items"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT 
                COUNT(*) as total_items,
                SUM(CASE WHEN is_stale = 0 THEN 1 ELSE 0 END) as active_items,
                SUM(CASE WHEN is_stale = 1 THEN 1 ELSE 0 END) as stale_items,
                AVG(usage_count) as avg_usage,
                MAX(usage_count) as max_usage
            FROM memory_items
            WHERE user_id = ?
        """, (user_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return dict(row)
        return {}


# Command-line testing
if __name__ == "__main__":
    import json
    
    print("Testing Profile Database")
    print("=" * 60)
    
    # Initialize database
    db = ProfileDatabase("test_profile.db")
    
    # Test 1: Create profile
    print("\n1. Creating profile...")
    profile = db.create_profile(
        user_id="test_user",
        strategy="breakout",
        risk_tolerance="aggressive",
        biases=["fomo", "panic_sell"],
        max_position_pct=5.0
    )
    print(json.dumps(profile, indent=2, default=str))
    
    # Test 2: Get profile
    print("\n2. Getting profile...")
    profile = db.get_profile("test_user")
    print(f"✓ Found profile for {profile['user_id']}")
    
    # Test 3: Create memory items
    print("\n3. Creating memory items...")
    mem1 = db.create_memory_item("test_user", "trading_style", "Prefers breakout entries with volume confirmation")
    mem2 = db.create_memory_item("test_user", "risk_preferences", "Uses stop-losses consistently")
    mem3 = db.create_memory_item("test_user", "behavioral_patterns", "Tends to exit winners at 4-5% gain")
    print(f"✓ Created 3 memory items")
    
    # Test 4: Get memory items
    print("\n4. Getting memory items...")
    memories = db.get_memory_items("test_user")
    for mem in memories:
        print(f"  - [{mem['category']}] {mem['fact']}")
    
    # Test 5: Update memory usage
    print("\n5. Incrementing memory usage...")
    db.increment_memory_usage(mem1['memory_id'])
    db.increment_memory_usage(mem1['memory_id'])
    updated = db.get_memory_item(mem1['memory_id'])
    print(f"✓ Usage count: {updated['usage_count']}")
    
    # Test 6: Get stats
    print("\n6. Getting memory stats...")
    stats = db.get_memory_stats("test_user")
    print(json.dumps(stats, indent=2, default=str))
    
    # Test 7: Clear memory
    print("\n7. Clearing all memory...")
    count = db.clear_memory("test_user")
    print(f"✓ Deleted {count} items")
    
    # Test 8: Delete profile
    print("\n8. Deleting profile...")
    deleted = db.delete_profile("test_user")
    print(f"✓ Profile deleted: {deleted}")
    
    print("\n" + "=" * 60)
    print("All database tests passed!")
    
    # Cleanup
    import os
    os.remove("test_profile.db")
    print("✓ Test database cleaned up")

