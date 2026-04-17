"""
Real-Time File Watcher Module

Monitors raw/ directory for new review files and triggers 
incremental pipeline updates without manual re-runs.
"""

from __future__ import annotations

import time
import json
from pathlib import Path
from datetime import datetime
from typing import Callable, Optional

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    HAS_WATCHDOG = True
except ImportError:
    HAS_WATCHDOG = False


class ReviewFileHandler(FileSystemEventHandler):
    """Handler for new review files."""
    
    def __init__(self, callback: Callable[[Path], None], extensions: list[str] = None):
        self.callback = callback
        self.extensions = extensions or [".csv", ".jsonl"]
        self.processed_files = set()
        self.last_check = {}
    
    def on_created(self, event):
        """Called when a new file is created."""
        if event.is_dir:
            return
        
        file_path = Path(event.src_path)
        if file_path.suffix.lower() in self.extensions and file_path.name.startswith("reviews_"):
            time.sleep(0.5)  # Wait for file to finish writing
            if self._is_file_ready(file_path):
                try:
                    self.callback(file_path)
                    self.processed_files.add(str(file_path))
                    print(f"[{datetime.now()}] Processed new review file: {file_path.name}")
                except Exception as e:
                    print(f"Error processing file {file_path}: {e}")
    
    def on_modified(self, event):
        """Called when a file is modified."""
        if event.is_dir:
            return
        
        file_path = Path(event.src_path)
        if file_path.suffix.lower() in self.extensions and file_path.name.startswith("reviews_"):
            # Check if file size hasn't changed for a moment (writing complete)
            if self._is_file_ready(file_path):
                current_mtime = file_path.stat().st_mtime
                last_mtime = self.last_check.get(str(file_path), 0)
                
                if current_mtime > last_mtime and (current_mtime - last_mtime) > 2:
                    try:
                        self.callback(file_path)
                        self.last_check[str(file_path)] = current_mtime
                    except Exception as e:
                        print(f"Error processing file {file_path}: {e}")
    
    def _is_file_ready(self, file_path: Path, check_interval: float = 0.5, max_time: float = 5) -> bool:
        """Check if file is ready (not being written to)."""
        try:
            initial_size = file_path.stat().st_size
            time.sleep(check_interval)
            final_size = file_path.stat().st_size
            return initial_size == final_size
        except (OSError, FileNotFoundError):
            return False


class RealtimeReviewWatcher:
    """Watches for new reviews and triggers pipeline updates."""
    
    def __init__(self, watch_dir: Path, process_callback: Callable[[Path], None]):
        self.watch_dir = watch_dir
        self.process_callback = process_callback
        self.observer = None
        self.handler = None
    
    def start(self):
        """Start watching for file changes."""
        if not HAS_WATCHDOG:
            print("watchdog library not installed. Run: pip install watchdog")
            return False
        
        self.handler = ReviewFileHandler(self.process_callback)
        self.observer = Observer()
        self.observer.schedule(self.handler, str(self.watch_dir), recursive=False)
        self.observer.start()
        print(f"[{datetime.now()}] Started watching: {self.watch_dir}")
        return True
    
    def stop(self):
        """Stop watching for file changes."""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            print(f"[{datetime.now()}] Stopped watcher")
    
    def __enter__(self):
        self.start()
        return self
    
    def __exit__(self, *args):
        self.stop()


def incremental_pipeline_update(
    reviews_path: Path,
    processed_dir: Path,
    engine: str = "pandas",
):
    """
    Process newly added reviews and update outputs incrementally.
    
    Instead of re-processing all data, this merges new reviews with existing processed data.
    """
    import pandas as pd
    import sys
    from pathlib import Path as PathlibPath
    
    PROJECT_ROOT = reviews_path.parent.parent
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.append(str(PROJECT_ROOT))
    
    from engine.spark_processor import process_reviews
    from engine.aspect_analyzer import analyze_reviews
    
    try:
        # Load new reviews
        new_reviews = pd.read_csv(reviews_path)
        
        # Load existing processed reviews
        processed_reviews_path = processed_dir / "reviews_enriched.csv"
        if processed_reviews_path.exists():
            existing_reviews = pd.read_csv(processed_reviews_path)
            # Combine with new reviews (remove duplicates)
            all_reviews = pd.concat([existing_reviews, new_reviews], ignore_index=True)
            all_reviews = all_reviews.drop_duplicates(subset=["review_id"], keep="last")
        else:
            all_reviews = new_reviews
        
        # Process
        processed_reviews = process_reviews(reviews_path, processed_dir, engine=engine)
        
        # Update outputs
        processed_reviews.to_csv(processed_reviews_path, index=False)
        
        # Update derivative outputs
        aspect_mentions, requirements = analyze_reviews(processed_reviews)
        aspect_mentions.to_csv(processed_dir / "aspect_mentions.csv", index=False)
        requirements.to_csv(processed_dir / "requirements.csv", index=False)
        
        print(f"[{datetime.now()}] Incremental update complete: {len(new_reviews)} new reviews processed")
        
    except Exception as e:
        print(f"[{datetime.now()}] Error during incremental update: {e}")


def create_watcher_config(data_dir: Path) -> dict:
    """Create configuration for file watcher."""
    return {
        "watch_directory": str(data_dir / "raw"),
        "target_files": ["reviews_raw.csv", "reviews_raw.jsonl"],
        "process_engine": "pandas",
        "timestamp": datetime.now().isoformat(),
    }


def save_watcher_state(state_file: Path, state: dict):
    """Save watcher state for monitoring."""
    with open(state_file, "w") as f:
        json.dump(state, f, indent=2, default=str)


def load_watcher_state(state_file: Path) -> dict:
    """Load previous watcher state."""
    if state_file.exists():
        with open(state_file) as f:
            return json.load(f)
    return {}
