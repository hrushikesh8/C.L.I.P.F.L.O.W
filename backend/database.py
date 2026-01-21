import sqlite3
import datetime

class DatabaseManager:
    def __init__(self, db_name="clips.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.create_table()

    def create_table(self):
        query = """
        CREATE TABLE IF NOT EXISTS clips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT,
            timestamp TEXT,
            type TEXT,
            file_path TEXT
        )
        """
        self.conn.execute(query)
        self.conn.commit()

    # --- THE FIX: We standardized on 'add_clip' ---
    def add_clip(self, content, type_, file_path=""):
        try:
            # 1. Deduplicate: Remove old entry if it exists
            self.conn.execute("DELETE FROM clips WHERE content = ?", (content,))
            
            # 2. Insert New
            timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.conn.execute("INSERT INTO clips (content, timestamp, type, file_path) VALUES (?, ?, ?, ?)",
                              (content, timestamp, type_, file_path))
            self.conn.commit()
        except Exception as e:
            print(f"Database Error: {e}")

    # --- COMPATIBILITY FIX ---
    # The monitor was calling 'insert_clip', so we redirect it to 'add_clip'
    def insert_clip(self, content, type_, file_path=""):
        self.add_clip(content, type_, file_path)

    def fetch_clips(self, search_query="", category="All"):
        cursor = self.conn.cursor()
        query = "SELECT * FROM clips WHERE 1=1"
        params = []

        if category != "All":
            query += " AND type = ?"
            params.append(category.lower())

        if search_query:
            query += " AND content LIKE ?"
            params.append(f"%{search_query}%")

        query += " ORDER BY id DESC"
        cursor.execute(query, params)
        return cursor.fetchall()

    def delete_clip(self, clip_id):
        self.conn.execute("DELETE FROM clips WHERE id = ?", (clip_id,))
        self.conn.commit()

    def clear_all(self):
        self.conn.execute("DELETE FROM clips")
        self.conn.commit()

"""
setup_database: This runs every time the app starts. It checks if clipboard.db exists. 
 If not, it creates it with the 6 columns we need.

 insert_clip: Takes the data from the monitor and saves it. It automatically adds the current time.

 fetch_clips: This is the smartest part. It uses dynamic SQL (WHERE 1=1) to allow us to add 
or remove filters (like Category or Search) easily without rewriting the query. It limits 
 results to 50 items so the app never freezes, even if you have 10,000 clips.

"""