import sqlite3
import json
from datetime import datetime

def show_logs():
    print("="*80)
    print("COUNSELAI QUERY LOGS (Reviewer View)")
    print("="*80)
    
    conn = sqlite3.connect('counselai.db')
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, session_id, query, legal_domain, applicable_acts, 
                   relevant_sections, constitutional_articles, created_at 
            FROM query_logs 
            ORDER BY created_at DESC 
            LIMIT 5
        ''')
        
        rows = cursor.fetchall()
        if not rows:
            print("No query logs found in the database.")
            return

        for row in rows:
            (log_id, session_id, query, legal_domain, acts, 
             sections, articles, created_at) = row
             
            print(f"\n[ Log ID: {log_id} | Time: {created_at} ]")
            print(f"User Query: {query}")
            print(f"Detected Domain: {legal_domain}")
            
            # Parse JSON strings safely
            try: acts_list = json.loads(acts) if acts else []
            except: acts_list = []
            
            try: sections_list = json.loads(sections) if sections else []
            except: sections_list = []
            
            print(f"Laws Referenced: {', '.join(acts_list) if acts_list else 'None'}")
            print(f"Sections/Articles: {', '.join(sections_list) if sections_list else 'None'}")
            print("-" * 80)
            
    except sqlite3.OperationalError as e:
        print(f"Error accessing database: {e}")
        print("Make sure you have run a chat query first so the table exists.")
    finally:
        conn.close()

if __name__ == "__main__":
    show_logs()
