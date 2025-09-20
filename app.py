# Save this as: app.py (Replace your existing app.py)

from flask import Flask, request, redirect, render_template_string, jsonify
import sqlite3
import random
import string
import validators
import os
from datetime import datetime

app = Flask(__name__)

# Initialize database
def init_db():
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE NOT NULL,
            original_url TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            click_count INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))

# HTML template (updated for production)
HOME_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>My URL Shortener</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            max-width: 700px; margin: 30px auto; padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh; margin: 0; display: flex; align-items: center; justify-content: center;
        }
        .container { 
            background: white; padding: 40px; border-radius: 15px; 
            box-shadow: 0 15px 35px rgba(0,0,0,0.1); width: 100%; max-width: 500px;
        }
        h1 { color: #333; text-align: center; margin-bottom: 30px; }
        .server-info { 
            background: #e8f4f8; padding: 15px; border-radius: 8px; 
            margin-bottom: 25px; font-size: 0.9em; color: #555;
            text-align: center;
        }
        input[type="url"] { 
            width: 100%; padding: 12px; margin: 10px 0; border: 2px solid #e1e5e9; 
            border-radius: 8px; font-size: 16px; box-sizing: border-box;
        }
        input[type="url"]:focus { border-color: #667eea; outline: none; }
        button { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
            color: white; padding: 12px 25px; border: none; border-radius: 8px; 
            cursor: pointer; font-size: 16px; width: 100%; font-weight: bold;
        }
        button:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(0,0,0,0.2); }
        .result { 
            margin-top: 25px; padding: 20px; background: #d4edda; 
            border-radius: 8px; border-left: 4px solid #28a745;
        }
        .url-display { 
            background: #f8f9fa; padding: 10px; border-radius: 5px; 
            border: 1px solid #dee2e6; font-family: monospace; word-break: break-all;
            margin: 10px 0;
        }
        .copy-btn { 
            background: #28a745; padding: 8px 15px; font-size: 14px; 
            margin-top: 10px; width: auto;
        }
        .stats { margin-top: 15px; font-size: 0.85em; color: #666; }
        .url-list { margin-top: 30px; }
        .url-item { 
            background: #f8f9fa; padding: 15px; margin: 10px 0; 
            border-radius: 8px; border-left: 3px solid #667eea;
        }
        .url-item .short { font-weight: bold; color: #667eea; }
        .url-item .original { color: #666; font-size: 0.9em; margin-top: 5px; word-break: break-all; }
        .url-item .stats { font-size: 0.8em; color: #999; margin-top: 8px; }
        .footer { text-align: center; margin-top: 30px; font-size: 0.8em; color: #666; }
        @media (max-width: 600px) {
            body { padding: 10px; }
            .container { padding: 20px; }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔗 My URL Shortener</h1>
        
        <div class="server-info">
            <strong>🌐 Live on Render!</strong><br>
            {{ base_url }}<br>
            <small>Share this URL with anyone!</small>
        </div>
        
        <form method="POST">
            <input type="url" name="url" placeholder="Enter your long URL here..." required>
            <br>
            <button type="submit">Shorten URL</button>
        </form>
        
        {% if short_url %}
        <div class="result">
            <strong>✅ Your shortened URL:</strong>
            <div class="url-display">{{ short_url }}</div>
            <button class="copy-btn" onclick="copyToClipboard('{{ short_url }}')">📋 Copy URL</button>
            <div class="stats">
                <a href="/stats/{{ short_code }}" target="_blank">📊 View Stats</a>
            </div>
        </div>
        {% endif %}
        
        {% if recent_urls %}
        <div class="url-list">
            <h3>📝 Recent URLs</h3>
            {% for url in recent_urls %}
            <div class="url-item">
                <div class="short">{{ base_url }}/{{ url.short_code }}</div>
                <div class="original">{{ url.original_url }}</div>
                <div class="stats">👆 {{ url.click_count }} clicks • {{ url.created_at }}</div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        
        <div class="footer">
            <p>Made with ❤️ using Flask • Hosted on Render</p>
        </div>
    </div>

    <script>
        function copyToClipboard(text) {
            navigator.clipboard.writeText(text).then(function() {
                alert('URL copied to clipboard! 🎉');
            });
        }
    </script>
</body>
</html>
'''

@app.route('/', methods=['GET', 'POST'])
def home():
    # Get the base URL from request
    base_url = request.host_url.rstrip('/')
    
    if request.method == 'POST':
        original_url = request.form['url']
        
        if not validators.url(original_url):
            return render_template_string(HOME_TEMPLATE, 
                                        base_url=base_url,
                                        error="Invalid URL")
        
        # Generate unique short code
        while True:
            short_code = generate_short_code()
            conn = sqlite3.connect('urls.db')
            cursor = conn.cursor()
            cursor.execute('SELECT short_code FROM urls WHERE short_code = ?', (short_code,))
            if not cursor.fetchone():
                break
            conn.close()
        
        # Store in database
        conn = sqlite3.connect('urls.db')
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO urls (short_code, original_url) VALUES (?, ?)',
            (short_code, original_url)
        )
        conn.commit()
        conn.close()
        
        short_url = f"{base_url}/{short_code}"
        
        # Get recent URLs for display
        conn = sqlite3.connect('urls.db')
        cursor = conn.cursor()
        cursor.execute('SELECT short_code, original_url, created_at, click_count FROM urls ORDER BY created_at DESC LIMIT 5')
        recent_urls = []
        for row in cursor.fetchall():
            recent_urls.append({
                'short_code': row[0],
                'original_url': row[1][:60] + '...' if len(row[1]) > 60 else row[1],
                'created_at': row[2],
                'click_count': row[3]
            })
        conn.close()
        
        return render_template_string(HOME_TEMPLATE, 
                                    base_url=base_url,
                                    short_url=short_url,
                                    short_code=short_code,
                                    recent_urls=recent_urls)
    
    # Get recent URLs for initial load
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    cursor.execute('SELECT short_code, original_url, created_at, click_count FROM urls ORDER BY created_at DESC LIMIT 5')
    recent_urls = []
    for row in cursor.fetchall():
        recent_urls.append({
            'short_code': row[0],
            'original_url': row[1][:60] + '...' if len(row[1]) > 60 else row[1],
            'created_at': row[2],
            'click_count': row[3]
        })
    conn.close()
    
    return render_template_string(HOME_TEMPLATE, 
                                base_url=base_url,
                                recent_urls=recent_urls)

@app.route('/<short_code>')
def redirect_url(short_code):
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT original_url FROM urls WHERE short_code = ?', (short_code,))
    result = cursor.fetchone()
    
    if result:
        original_url = result[0]
        cursor.execute('UPDATE urls SET click_count = click_count + 1 WHERE short_code = ?', (short_code,))
        conn.commit()
        conn.close()
        return redirect(original_url)
    else:
        conn.close()
        return "<h1>404 - URL not found</h1><p>The short URL you're looking for doesn't exist.</p>", 404

@app.route('/stats/<short_code>')
def url_stats(short_code):
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT original_url, created_at, click_count FROM urls WHERE short_code = ?',
        (short_code,)
    )
    result = cursor.fetchone()
    conn.close()
    
    if result:
        stats_html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>URL Stats - {short_code}</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body {{ font-family: Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; background: #f5f5f5; }}
                .container {{ background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .stat-box {{ background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 10px 0; }}
                .back-btn {{ background: #007bff; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; display: inline-block; }}
                .url-text {{ word-break: break-all; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 URL Statistics</h1>
                <div class="stat-box">
                    <p><strong>Short Code:</strong> {short_code}</p>
                    <p><strong>Original URL:</strong> <br><span class="url-text"><a href="{result[0]}" target="_blank">{result[0]}</a></span></p>
                    <p><strong>Created:</strong> {result[1]}</p>
                    <p><strong>Total Clicks:</strong> <span style="font-size: 1.5em; color: #28a745;">{result[2]}</span></p>
                </div>
                <br>
                <a href="/" class="back-btn">← Back to Home</a>
            </div>
        </body>
        </html>
        '''
        return stats_html
    else:
        return "<h1>404 - Stats not found</h1>", 404

# API endpoint for programmatic access
@app.route('/api/shorten', methods=['POST'])
def api_shorten():
    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'error': 'URL is required'}), 400
    
    original_url = data['url']
    
    if not validators.url(original_url):
        return jsonify({'error': 'Invalid URL'}), 400
    
    # Generate unique short code
    while True:
        short_code = generate_short_code()
        conn = sqlite3.connect('urls.db')
        cursor = conn.cursor()
        cursor.execute('SELECT short_code FROM urls WHERE short_code = ?', (short_code,))
        if not cursor.fetchone():
            break
        conn.close()
    
    # Store in database
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO urls (short_code, original_url) VALUES (?, ?)',
        (short_code, original_url)
    )
    conn.commit()
    conn.close()
    
    base_url = request.host_url.rstrip('/')
    return jsonify({
        'short_url': f"{base_url}/{short_code}",
        'short_code': short_code,
        'original_url': original_url
    })

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)