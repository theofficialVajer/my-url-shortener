# Save this as: cli_shortener.py

#!/usr/bin/env python3
"""
Simple command-line URL shortener that stores data locally
Usage: python cli_shortener.py [command] [url]
"""

import sqlite3
import random
import string
import sys
import validators
from datetime import datetime
import webbrowser

class URLShortener:
    def __init__(self, db_path='urls.db'):
        self.db_path = db_path
        self.init_db()
    
    def init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                click_count INTEGER DEFAULT 0,
                notes TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def generate_short_code(self, length=6):
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))
    
    def shorten_url(self, url, custom_code=None, notes=None):
        if not validators.url(url):
            return None, "Invalid URL format"
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Use custom code or generate one
        if custom_code:
            short_code = custom_code
            # Check if custom code already exists
            cursor.execute('SELECT short_code FROM urls WHERE short_code = ?', (short_code,))
            if cursor.fetchone():
                conn.close()
                return None, f"Custom code '{custom_code}' already exists"
        else:
            # Generate unique code
            while True:
                short_code = self.generate_short_code()
                cursor.execute('SELECT short_code FROM urls WHERE short_code = ?', (short_code,))
                if not cursor.fetchone():
                    break
        
        # Store in database
        cursor.execute(
            'INSERT INTO urls (short_code, original_url, notes) VALUES (?, ?, ?)',
            (short_code, url, notes)
        )
        conn.commit()
        conn.close()
        
        return short_code, None
    
    def get_original_url(self, short_code):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('SELECT original_url FROM urls WHERE short_code = ?', (short_code,))
        result = cursor.fetchone()
        
        if result:
            # Increment click count
            cursor.execute('UPDATE urls SET click_count = click_count + 1 WHERE short_code = ?', (short_code,))
            conn.commit()
            conn.close()
            return result[0]
        else:
            conn.close()
            return None
    
    def list_urls(self, limit=10):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'SELECT short_code, original_url, created_at, click_count, notes FROM urls ORDER BY created_at DESC LIMIT ?',
            (limit,)
        )
        results = cursor.fetchall()
        conn.close()
        return results
    
    def get_stats(self, short_code):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            'SELECT original_url, created_at, click_count, notes FROM urls WHERE short_code = ?',
            (short_code,)
        )
        result = cursor.fetchone()
        conn.close()
        return result
    
    def delete_url(self, short_code):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM urls WHERE short_code = ?', (short_code,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

def print_help():
    help_text = """
🔗 URL Shortener CLI

Usage:
    python cli_shortener.py shorten <url> [custom_code] [notes]
    python cli_shortener.py open <short_code>
    python cli_shortener.py list [number]
    python cli_shortener.py stats <short_code>
    python cli_shortener.py delete <short_code>

Examples:
    python cli_shortener.py shorten https://google.com
    python cli_shortener.py shorten https://google.com mycode "My Google link"
    python cli_shortener.py open abc123
    python cli_shortener.py list 5
    python cli_shortener.py stats abc123
    python cli_shortener.py delete abc123
"""
    print(help_text)

def main():
    shortener = URLShortener()
    
    if len(sys.argv) < 2:
        print_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == 'shorten':
        if len(sys.argv) < 3:
            print("❌ Error: URL required")
            return
        
        url = sys.argv[2]
        custom_code = sys.argv[3] if len(sys.argv) > 3 else None
        notes = sys.argv[4] if len(sys.argv) > 4 else None
        
        short_code, error = shortener.shorten_url(url, custom_code, notes)
        
        if error:
            print(f"❌ Error: {error}")
        else:
            print(f"✅ URL shortened!")
            print(f"📎 Short code: {short_code}")
            print(f"🔗 Original: {url}")
            if notes:
                print(f"📝 Notes: {notes}")
    
    elif command == 'open':
        if len(sys.argv) < 3:
            print("❌ Error: Short code required")
            return
        
        short_code = sys.argv[2]
        original_url = shortener.get_original_url(short_code)
        
        if original_url:
            print(f"🚀 Opening: {original_url}")
            webbrowser.open(original_url)
        else:
            print(f"❌ Error: Short code '{short_code}' not found")
    
    elif command == 'list':
        limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        urls = shortener.list_urls(limit)
        
        if not urls:
            print("📭 No URLs found")
            return
        
        print(f"📋 Your {len(urls)} most recent URLs:")
        print("-" * 80)
        for short_code, original_url, created_at, click_count, notes in urls:
            # Truncate long URLs
            display_url = original_url[:60] + "..." if len(original_url) > 60 else original_url
            notes_str = f" ({notes})" if notes else ""
            print(f"🔗 {short_code} -> {display_url}{notes_str}")
            print(f"   👆 {click_count} clicks • Created: {created_at}")
            print()
    
    elif command == 'stats':
        if len(sys.argv) < 3:
            print("❌ Error: Short code required")
            return
        
        short_code = sys.argv[2]
        stats = shortener.get_stats(short_code)
        
        if stats:
            original_url, created_at, click_count, notes = stats
            print(f"📊 Statistics for '{short_code}':")
            print(f"🔗 Original URL: {original_url}")
            print(f"📅 Created: {created_at}")
            print(f"👆 Total clicks: {click_count}")
            if notes:
                print(f"📝 Notes: {notes}")
        else:
            print(f"❌ Error: Short code '{short_code}' not found")
    
    elif command == 'delete':
        if len(sys.argv) < 3:
            print("❌ Error: Short code required")
            return
        
        short_code = sys.argv[2]
        
        # Show what will be deleted
        stats = shortener.get_stats(short_code)
        if not stats:
            print(f"❌ Error: Short code '{short_code}' not found")
            return
        
        original_url, created_at, click_count, notes = stats
        print(f"🗑️  About to delete:")
        print(f"   Code: {short_code}")
        print(f"   URL: {original_url}")
        print(f"   Clicks: {click_count}")
        
        confirm = input("❓ Are you sure? (y/N): ").lower().strip()
        if confirm == 'y':
            if shortener.delete_url(short_code):
                print("✅ URL deleted successfully")
            else:
                print("❌ Error: Could not delete URL")
        else:
            print("❌ Deletion cancelled")
    
    else:
        print(f"❌ Unknown command: {command}")
        print_help()

if __name__ == '__main__':
    main()
