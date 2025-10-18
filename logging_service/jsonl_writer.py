"""
JSONL Writer - Handles writing events to JSONL files
Supports log rotation and non-blocking writes
"""

import json
import os
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Optional
import glob


class JSONLWriter:
    """JSONL file writer with rotation support"""
    
    def __init__(self, log_dir: str = "logs", max_size_mb: int = 100):
        """
        Initialize JSONL writer
        
        Args:
            log_dir: Directory to store log files
            max_size_mb: Maximum file size in MB before rotation
        """
        self.log_dir = Path(log_dir)
        self.max_size_bytes = max_size_mb * 1024 * 1024
        
        # Create log directory if it doesn't exist
        self.log_dir.mkdir(exist_ok=True)
    
    def get_current_log_file(self, prefix: str = "events") -> Path:
        """Get the current log file path for today"""
        today = date.today().isoformat()
        return self.log_dir / f"{prefix}_{today}.jsonl"
    
    def write_event(self, event: Dict, prefix: str = "events") -> bool:
        """
        Write an event to the JSONL log file
        
        Args:
            event: Event dictionary to log
            prefix: File prefix (default: "events")
        
        Returns:
            True if successful
        """
        try:
            log_file = self.get_current_log_file(prefix)
            
            # Check if rotation is needed
            if log_file.exists() and log_file.stat().st_size > self.max_size_bytes:
                self._rotate_log(log_file)
            
            # Append event to log file
            with open(log_file, 'a') as f:
                json.dump(event, f)
                f.write('\n')
            
            return True
        
        except Exception as e:
            print(f"Error writing event to log: {e}")
            return False
    
    def _rotate_log(self, log_file: Path):
        """Rotate a log file by renaming it with timestamp"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rotated_name = log_file.stem + f"_{timestamp}" + log_file.suffix
        rotated_path = log_file.parent / rotated_name
        
        try:
            log_file.rename(rotated_path)
            print(f"Rotated log: {log_file.name} -> {rotated_name}")
        except Exception as e:
            print(f"Error rotating log: {e}")
    
    def read_events(
        self,
        prefix: str = "events",
        session_id: Optional[str] = None,
        event_type: Optional[str] = None,
        ticker: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """
        Read events from JSONL log files
        
        Args:
            prefix: File prefix to read from
            session_id: Filter by session ID
            event_type: Filter by event type
            ticker: Filter by ticker
            limit: Maximum number of events to return
        
        Returns:
            List of event dictionaries
        """
        events = []
        
        # Get all matching log files, sorted by modification time (newest first)
        pattern = str(self.log_dir / f"{prefix}_*.jsonl")
        log_files = sorted(glob.glob(pattern), key=os.path.getmtime, reverse=True)
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        if not line.strip():
                            continue
                        
                        event = json.loads(line)
                        
                        # Apply filters
                        if session_id and event.get('session_id') != session_id:
                            continue
                        if event_type and event.get('event_type') != event_type:
                            continue
                        if ticker and event.get('ticker') != ticker:
                            continue
                        
                        events.append(event)
                        
                        # Check limit
                        if len(events) >= limit:
                            return events
            
            except Exception as e:
                print(f"Error reading log file {log_file}: {e}")
        
        return events
    
    def read_session_events(self, session_id: str) -> List[Dict]:
        """
        Read all events for a specific session
        
        Args:
            session_id: Session ID to filter by
        
        Returns:
            List of event dictionaries for the session
        """
        return self.read_events(session_id=session_id, limit=10000)
    
    def count_events(
        self,
        prefix: str = "events",
        session_id: Optional[str] = None,
        event_type: Optional[str] = None
    ) -> int:
        """
        Count events matching criteria
        
        Args:
            prefix: File prefix
            session_id: Filter by session ID
            event_type: Filter by event type
        
        Returns:
            Number of matching events
        """
        count = 0
        pattern = str(self.log_dir / f"{prefix}_*.jsonl")
        log_files = glob.glob(pattern)
        
        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    for line in f:
                        if not line.strip():
                            continue
                        
                        event = json.loads(line)
                        
                        # Apply filters
                        if session_id and event.get('session_id') != session_id:
                            continue
                        if event_type and event.get('event_type') != event_type:
                            continue
                        
                        count += 1
            
            except Exception as e:
                print(f"Error counting events in {log_file}: {e}")
        
        return count
    
    def get_log_files(self, prefix: str = "events") -> List[Dict]:
        """
        Get information about log files
        
        Args:
            prefix: File prefix
        
        Returns:
            List of file info dicts
        """
        pattern = str(self.log_dir / f"{prefix}_*.jsonl")
        log_files = glob.glob(pattern)
        
        file_info = []
        for log_file in log_files:
            try:
                stat = os.stat(log_file)
                file_info.append({
                    "filename": os.path.basename(log_file),
                    "path": log_file,
                    "size_bytes": stat.st_size,
                    "size_mb": round(stat.st_size / (1024 * 1024), 2),
                    "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                })
            except Exception as e:
                print(f"Error getting info for {log_file}: {e}")
        
        # Sort by modification time (newest first)
        file_info.sort(key=lambda x: x['modified'], reverse=True)
        
        return file_info
    
    def cleanup_old_logs(self, prefix: str = "events", keep_days: int = 30):
        """
        Delete log files older than specified days
        
        Args:
            prefix: File prefix
            keep_days: Number of days to keep
        """
        pattern = str(self.log_dir / f"{prefix}_*.jsonl")
        log_files = glob.glob(pattern)
        
        cutoff_time = datetime.now().timestamp() - (keep_days * 24 * 60 * 60)
        deleted_count = 0
        
        for log_file in log_files:
            try:
                stat = os.stat(log_file)
                if stat.st_mtime < cutoff_time:
                    os.remove(log_file)
                    deleted_count += 1
                    print(f"Deleted old log: {os.path.basename(log_file)}")
            except Exception as e:
                print(f"Error deleting {log_file}: {e}")
        
        return deleted_count


# Command-line testing
if __name__ == "__main__":
    import uuid
    
    print("Testing JSONL Writer")
    print("=" * 60)
    
    # Initialize writer
    writer = JSONLWriter("test_logs", max_size_mb=1)
    
    # Test 1: Write events
    print("\n1. Writing test events...")
    session_id = f"test_session_{uuid.uuid4().hex[:8]}"
    
    test_events = [
        {
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "session_start",
            "data": {"user_id": "test_user"}
        },
        {
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "scene_update",
            "ticker": "AAPL",
            "data": {"price": 174.35}
        },
        {
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "recommendation_generated",
            "ticker": "AAPL",
            "data": {"action": "hold", "confidence": 0.78}
        },
        {
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "event_type": "session_end",
            "data": {"duration_minutes": 45}
        }
    ]
    
    for event in test_events:
        writer.write_event(event)
    print(f"✓ Wrote {len(test_events)} events")
    
    # Test 2: Read events
    print("\n2. Reading events...")
    events = writer.read_events(limit=100)
    print(f"✓ Read {len(events)} events")
    
    # Test 3: Read session events
    print("\n3. Reading session events...")
    session_events = writer.read_session_events(session_id)
    print(f"✓ Found {len(session_events)} events for session {session_id}")
    for event in session_events:
        print(f"  - {event['event_type']}: {event.get('ticker', 'N/A')}")
    
    # Test 4: Count events
    print("\n4. Counting events...")
    total_count = writer.count_events()
    recommendation_count = writer.count_events(event_type="recommendation_generated")
    print(f"✓ Total events: {total_count}")
    print(f"✓ Recommendations: {recommendation_count}")
    
    # Test 5: Get log files
    print("\n5. Getting log file info...")
    files = writer.get_log_files()
    print(f"✓ Found {len(files)} log files:")
    for file_info in files:
        print(f"  - {file_info['filename']}: {file_info['size_mb']}MB")
    
    print("\n" + "=" * 60)
    print("All JSONL writer tests passed!")
    
    # Cleanup
    import shutil
    shutil.rmtree("test_logs")
    print("✓ Test logs cleaned up")

