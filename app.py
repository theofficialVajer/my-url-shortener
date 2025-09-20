# Save this as: app.py (Final version with QR Code Generator)

from flask import Flask, request, redirect, render_template_string, jsonify, send_file
import sqlite3
import random
import string
import validators
import os
import qrcode
import io
import base64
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

def generate_qr_code(url):
    """Generate QR code for a URL and return as base64 string"""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(url)
    qr.make(fit=True)
    
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Convert to base64 string
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    img_str = base64.b64encode(buffer.getvalue()).decode()
    return img_str

# HTML template with QR code generator
HOME_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>My URL Shortener</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            margin: 0; padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh; display: flex; align-items: center; justify-content: center;
        }
        .main-wrapper {
            display: flex; gap: 30px; width: 100%; max-width: 1100px; align-items: flex-start;
        }
        .container { 
            background: white; padding: 40px; border-radius: 15px; 
            box-shadow: 0 15px 35px rgba(0,0,0,0.1); width: 100%; max-width: 500px;
        }
        .sidebar {
            background: rgba(255,255,255,0.15); backdrop-filter: blur(10px);
            padding: 30px; border-radius: 15px; min-width: 320px;
            border: 1px solid rgba(255,255,255,0.2);
        }
        .sidebar h3 { color: white; margin-top: 0; font-size: 1.2em; }
        .sidebar p, .sidebar li { color: rgba(255,255,255,0.9); font-size: 0.9em; line-height: 1.6; }
        .sidebar ul { padding-left: 20px; }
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
            transition: all 0.3s ease;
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
            margin-top: 10px; width: auto; margin-right: 10px;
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
        
        /* QR Code Styles */
        .qr-section {
            background: rgba(255,255,255,0.2); padding: 20px; border-radius: 12px;
            margin: 20px 0; text-align: center;
        }
        .qr-code-img {
            background: white; padding: 15px; border-radius: 10px;
            display: inline-block; margin: 15px 0;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        .qr-code-img img {
            display: block; max-width: 200px; height: auto;
        }
        .qr-buttons {
            display: flex; gap: 10px; justify-content: center; margin-top: 15px;
        }
        .qr-btn {
            background: #28a745; color: white; padding: 10px 15px;
            border: none; border-radius: 6px; cursor: pointer;
            font-size: 14px; text-decoration: none;
            display: inline-block;
        }
        .qr-btn:hover { background: #218838; color: white; text-decoration: none; }
        .tip-box {
            background: rgba(255,255,255,0.1); border-left: 3px solid #28a745;
            padding: 15px; margin: 15px 0; border-radius: 0 8px 8px 0;
        }
        .feature-list {
            background: rgba(255,255,255,0.1); padding: 15px; border-radius: 8px;
            margin: 15px 0;
        }
        
        @media (max-width: 900px) {
            .main-wrapper { flex-direction: column; }
            .sidebar { min-width: auto; }
            body { padding: 10px; }
            .container { padding: 20px; }
            .qr-buttons { flex-direction: column; }
        }
    </style>
</head>
<body>
    <div class="main-wrapper">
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
                <button class="copy-btn" onclick="generateQR('{{ short_url }}', '{{ short_code }}')">🔲 Generate QR</button>
                <div class="stats">
                    <a href="/stats/{{ short_code }}" target="_blank">📊 View Stats</a>
                </div>
                
                <!-- QR Code Display (hidden initially) -->
                <div id="qr-display-{{ short_code }}" class="qr-section" style="display: none;">
                    <h4 style="color: white; margin-top: 0;">📱 QR Code</h4>
                    <div class="qr-code-img" id="qr-code-{{ short_code }}"></div>
                    <div class="qr-buttons">
                        <button class="qr-btn" onclick="downloadQR('{{ short_code }}')">📥 Download</button>
                        <button class="qr-btn" onclick="copyQRImage('{{ short_code }}')">📋 Copy Image</button>
                    </div>
                </div>
            </div>
            {% endif %}
            
            {% if recent_urls %}
            <div class="url-list">
                <h3>📝 Recent URLs</h3>
                {% for url in recent_urls %}
                <div class="url-item">
                    <div class="short">{{ base_url }}/{{ url.short_code }} 
                        <button class="qr-btn" style="margin-left: 10px; padding: 5px 10px; font-size: 12px;" 
                                onclick="generateQR('{{ base_url }}/{{ url.short_code }}', '{{ url.short_code }}')">🔲 QR</button>
                    </div>
                    <div class="original">{{ url.original_url }}</div>
                    <div class="stats">👆 {{ url.click_count }} clicks • {{ url.created_at }}</div>
                    
                    <!-- QR Code Display for recent URLs -->
                    <div id="qr-display-{{ url.short_code }}" class="qr-section" style="display: none;">
                        <div class="qr-code-img" id="qr-code-{{ url.short_code }}"></div>
                        <div class="qr-buttons">
                            <button class="qr-btn" onclick="downloadQR('{{ url.short_code }}')">📥 Download</button>
                        </div>
                    </div>
                </div>
                {% endfor %}
            </div>
            {% endif %}
            
            <div class="footer">
                <p>Made with ❤️ by theofficialVajer</p>
            </div>
        </div>
        
        <!-- Right Sidebar -->
        <div class="sidebar">
            <h3>🔲 QR Code Generator</h3>
            <div class="tip-box">
                <h4 style="color: white; margin-top: 0;">How to use:</h4>
                <ol style="color: rgba(255,255,255,0.9);">
                    <li>Shorten your URL</li>
                    <li>Click "🔲 Generate QR"</li>
                    <li>Download or copy the QR code</li>
                    <li>Share anywhere!</li>
                </ol>
            </div>
            
            <div class="feature-list">
                <h4 style="color: white; margin-top: 0;">🌟 QR Features</h4>
                <ul>
                    <li>✅ High-quality PNG format</li>
                    <li>✅ Perfect for print & digital</li>
                    <li>✅ Instant download</li>
                    <li>✅ Mobile-optimized scanning</li>
                </ul>
            </div>
            
            <div class="tip-box">
                <h4 style="color: white; margin-top: 0;">💡 Pro Tips</h4>
                <ul>
                    <li>QR codes work great on business cards</li>
                    <li>Perfect for event flyers</li>
                    <li>Add to social media posts</li>
                    <li>Print on merchandise</li>
                </ul>
            </div>
            
            <div class="feature-list">
                <h4 style="color: white; margin-top: 0;">🔗 Other Features</h4>
                <ul>
                    <li>✅ Click tracking</li>
                    <li>✅ No registration needed</li>
                    <li>✅ Mobile friendly</li>
                    <li>✅ API access available</li>
                </ul>
            </div>
        </div>
    </div>

    <script>
        function copyToClipboard(text) {
            navigator.clipboard.writeText(text).then(function() {
                alert('URL copied to clipboard! 🎉');
            });
        }
        
        function generateQR(url, shortCode) {
            // Show loading
            const qrDisplay = document.getElementById(`qr-display-${shortCode}`);
            const qrCodeDiv = document.getElementById(`qr-code-${shortCode}`);
            
            qrDisplay.style.display = 'block';
            qrCodeDiv.innerHTML = '<p style="color: #333;">Generating QR code...</p>';
            
            // Fetch QR code from server
            fetch('/qr/' + shortCode)
                .then(response => response.json())
                .then(data => {
                    if (data.qr_code) {
                        qrCodeDiv.innerHTML = `<img src="data:image/png;base64,${data.qr_code}" alt="QR Code" id="qr-img-${shortCode}">`;
                    } else {
                        qrCodeDiv.innerHTML = '<p style="color: red;">Error generating QR code</p>';
                    }
                })
                .catch(error => {
                    qrCodeDiv.innerHTML = '<p style="color: red;">Error generating QR code</p>';
                });
        }
        
        function downloadQR(shortCode) {
            const img = document.getElementById(`qr-img-${shortCode}`);
            if (img) {
                const link = document.createElement('a');
                link.href = img.src;
                link.download = `qr-code-${shortCode}.png`;
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
            }
        }
        
        function copyQRImage(shortCode) {
            const img = document.getElementById(`qr-img-${shortCode}`);
            if (img) {
                // Convert base64 to blob and copy to clipboard
                fetch(img.src)
                    .then(res => res.blob())
                    .then(blob => {
                        navigator.clipboard.write([
                            new ClipboardItem({ 'image/png': blob })
                        ]);
                        alert('QR code image copied to clipboard! 📋');
                    })
                    .catch(err => {
                        alert('Could not copy image. Try downloading instead.');
                    });
            }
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
        
        # Get recent URLs for display + stats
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

@app.route('/qr/<short_code>')
def generate_qr_endpoint(short_code):
    """Generate QR code for a shortened URL"""
    conn = sqlite3.connect('urls.db')
    cursor = conn.cursor()
    cursor.execute('SELECT original_url FROM urls WHERE short_code = ?', (short_code,))
    result = cursor.fetchone()
    conn.close()
    
    if result:
        base_url = request.host_url.rstrip('/')
        short_url = f"{base_url}/{short_code}"
        qr_code = generate_qr_code(short_url)
        return jsonify({'qr_code': qr_code, 'short_url': short_url})
    else:
        return jsonify({'error': 'URL not found'}), 404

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