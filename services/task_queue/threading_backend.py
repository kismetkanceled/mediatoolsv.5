import threading
import queue
import uuid
import time
from services.database import get_db_connection

# Global in-memory queue
task_queue = queue.Queue()

def update_task_status(task_id, status, result=None, error=None):
    try:
        conn = get_db_connection()
        conn.execute('UPDATE tasks SET status = ?, result = ?, error = ? WHERE id = ?',
                     (status, result, error, task_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"DB Error updating task {task_id}: {e}")

def worker():
    while True:
        task_id, func, args = task_queue.get()
        try:
            update_task_status(task_id, 'processing')
            result = func(*args)
            update_task_status(task_id, 'completed', result=str(result))
        except Exception as e:
            update_task_status(task_id, 'failed', error=str(e))
            print(f"Task {task_id} failed: {e}")
        finally:
            task_queue.task_done()

def start_workers(num_workers=2):
    # CLEANUP: Mark any stuck 'processing' tasks as 'failed' on startup
    try:
        conn = get_db_connection()
        conn.execute("UPDATE tasks SET status='failed', error='Server restarted during process' WHERE status='processing'")
        conn.commit()
        conn.close()
    except Exception:
        pass

    try:
        workers_count = int(num_workers)
    except (ValueError, TypeError):
        workers_count = 2
        
    print(f"Starting {workers_count} worker threads...")
    for _ in range(workers_count):
        threading.Thread(target=worker, daemon=True).start()

def enqueue_task(func, *args):
    task_id = str(uuid.uuid4())
    try:
        conn = get_db_connection()
        conn.execute('INSERT INTO tasks (id, type, status) VALUES (?, ?, ?)', 
                     (task_id, func.__name__, 'pending'))
        conn.commit()
        conn.close()
        task_queue.put((task_id, func, args))
        return task_id
    except Exception as e:
        print(f"Error enqueuing task: {e}")
        return None
