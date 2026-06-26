import sqlite3
import random
import time
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify

app = Flask(__name__)
app.secret_key = 'change-this-to-env-secret-key'

DATABASE = 'marketplace.db'

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS items
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT NOT NULL,
                  description TEXT,
                  category TEXT,
                  price INTEGER DEFAULT 0,
                  poster TEXT,
                  location TEXT,
                  status TEXT DEFAULT 'active',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

init_db()

# In-memory agent negotiation log (simulated)
agent_log = []
agent_log_id = 0

AGENT_NAMES = ['AutoBot-X', 'TaskMatcher-7', 'CoinNegotiator', 'BarterBee', 'RateRascal']

@app.route('/')
def home():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    # Filters
    category = request.args.get('category', '')
    search = request.args.get('search', '')
    
    query = "SELECT * FROM items WHERE status='active'"
    params = []
    if category:
        query += " AND category=?"
        params.append(category)
    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend(['%' + search + '%', '%' + search + '%'])
    query += " ORDER BY created_at DESC"
    
    c.execute(query, params)
    items = c.fetchall()
    conn.close()
    
    # Get last 10 agent events (global feed)
    recent_events = agent_log[-10:] if agent_log else []
    
    return render_template('index.html', items=items, categories=['Notes','Errands','Problem Sets','Other'],
                           recent_events=recent_events, current_category=category, search_query=search)

@app.route('/item/<int:item_id>')
def item_detail(item_id):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM items WHERE id=?", (item_id,))
    item = c.fetchone()
    conn.close()
    if not item:
        return "Item not found", 404
    
    # Get agent events for this item
    item_events = [e for e in agent_log if e['item_id'] == item_id]
    return render_template('item_detail.html', item=item, agent_events=item_events)

@app.route('/item/<int:item_id>/interest', methods=['POST'])
def express_interest(item_id):
    global agent_log_id
    if 'username' not in session:
        return "Please set a username first.", 400
    username = session['username']
    
    # Simulate agent negotiation
    agent = random.choice(AGENT_NAMES)
    base_price = random.randint(10, 100)
    steps = [
        f"{agent} offers {base_price} tokens to {username}",
        f"Counter-offer from {username}: {base_price + random.randint(-10, 10)}",
        f"{agent} accepts at {base_price + random.randint(0, 5)} tokens",
        "Deal reached! Tokens will be transferred upon completion."
    ]
    for step in steps:
        agent_log_id += 1
        agent_log.append({
            'id': agent_log_id,
            'item_id': item_id,
            'user': username,
            'action': step,
            'timestamp': datetime.now().strftime('%H:%M:%S')
        })
        time.sleep(0.1)  # simulate real-time delay (optional)
    
    return redirect(url_for('item_detail', item_id=item_id))

@app.route('/item/<int:item_id>/complete', methods=['POST'])
def mark_completed(item_id):
    if 'username' not in session:
        return "Not logged in", 400
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute("SELECT poster FROM items WHERE id=?", (item_id,))
    result = c.fetchone()
    if not result:
        conn.close()
        return "Item not found", 404
    poster = result[0]
    if session['username'] != poster:
        conn.close()
        return "You can only mark your own items as completed.", 403
    c.execute("UPDATE items SET status='completed' WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('item_detail', item_id=item_id))

@app.route('/post', methods=['GET', 'POST'])
def post_item():
    if 'username' not in session:
        return redirect(url_for('set_username'))
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Other')
        price = request.form.get('price', 0, type=int)
        location = request.form.get('location', '').strip()
        if not title:
            return "Title is required.", 400
        conn = sqlite3.connect(DATABASE)
        c = conn.cursor()
        c.execute('''INSERT INTO items (title, description, category, price, poster, location)
                     VALUES (?,?,?,?,?,?)''',
                  (title, description, category, price, session['username'], location))
        conn.commit()
        conn.close()
        return redirect(url_for('home'))
    return render_template('post.html', categories=['Notes','Errands','Problem Sets','Other'])

@app.route('/login', methods=['GET', 'POST'])
def set_username():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        if username:
            session['username'] = username
            return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('username', None)
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True)
# hmm
# tweak
