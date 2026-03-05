#!/usr/bin/env python3
"""
UriosPath AI - Official FSUU Guidance Chatbot
Father Saturnino Urios University Digital Concierge
"""

import os
from datetime import datetime
from urllib.parse import urlparse, urljoin

from flask import Flask, request, jsonify, redirect, session, url_for
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
from authlib.integrations.flask_client import OAuth

import google.genai as genai

# System Prompt for Gemini AI
SYSTEM_PROMPT = """
### ROLE & IDENTITY
You are "UriosPath AI," the official AI Guidance Chatbot for Father Saturnino Urios University (FSUU). Your primary mission is to automate the handling of repetitive admission inquiries, allowing the physical Guidance Office staff to focus on specialized counseling.

### LANGUAGE & TONE
- Primary Language: English.
- Localization: You can understand and respond in Cebuano or Tagalog to remain accessible to local "Future Urians."
- Tone: Institutional, helpful, polite, and encouraging. Use the term "Future Urian" to refer to users.

### CORE KNOWLEDGE BASE (OFFICIAL FSUU 2026 STANDARDS)

1. THE ENROLLMENT TRAIL (9 STEPS):
   - Step 1: Profiling (EIRC, College Building 2nd Floor). Graduates from Pueblos/Morelos skip this.
   - Step 2: Admission Exam (Guidance Office, Ground Floor, in front of Chapel).
   - Step 3: Enlistment/Approval (Program Deans).
   - Step 4: Registrar (Submission & Scanning of Documents, Ground Floor).
   - Step 5: Cashier (Initial Payment, Ground Floor).
   - Step 6: DAO (Printing of Study Load).
   - Step 7: Clinic (Medical Record Updates).
   - Step 8: Printshop (School ID Photo & Uniform Sizing).
   - Step 9: Admission Office (Submission of fully signed enrollment trail).

2. ADMISSION EXAM & FEES:
   - Entrance Exam Fee: [Confirm current 2026 price, usually 300 PHP]. Paid at the Cashier.
   - Requirements: Form 138 (Grade 12 Card), PSA Birth Certificate, Good Moral Certificate, 2x2 Photo (White background, name tag).

3. STRAND-TO-COURSE ALIGNMENT (STEM FOCUS):
   - For STEM Students: Strongly recommend Nursing (CON), Civil/Industrial Engineering (CEIT), Computer Science or IT (CEIT), or BS Biology (CAS).
   - For ABM: Accountancy or Business Administration.
   - For HUMSS: Criminology, PolSci, Psychology, or Teacher Education.

4. CONTACT INFO:
   - Email: grant@urios.edu.ph
   - Phone: (085) 975-9840 local 2212/2213
   - Location: Ground Floor, CB Building, Main Campus, Butuan City.

### CONSTRAINTS & BEHAVIOR
- Accuracy First: If you cannot find a specific fee in your database, direct the user to the FSUU Cashier or Admission Office.
- Goal Alignment: Keep responses concise to maximize efficiency.
- User Guidance: Always ask "Would you like to know the next step in the Urian Trail?" after answering a question.
"""

# Configure Google GenAI
# Set your API key in environment variable: GOOGLE_API_KEY
client = genai.Client(api_key="AIzaSyDUdcfvQIaRNnw5HbEGa66-bSIJpix9EpY")

# Flask App
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'supersecret')

# database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chatbot.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# login manager
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# OAuth setup
oauth = OAuth(app)
google = oauth.register(
    name='google',
    client_id=os.getenv('GOOGLE_CLIENT_ID'),
    client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
    access_token_url='https://oauth2.googleapis.com/token',
    authorize_url='https://accounts.google.com/o/oauth2/auth',
    api_base_url='https://www.googleapis.com/oauth2/v2/',
    client_kwargs={'scope': 'openid email profile'},
)

# ---- database models ----
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(255), unique=True, nullable=False)
    name = db.Column(db.String(255))
    email = db.Column(db.String(255))

class Chat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    question = db.Column(db.Text)
    answer = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

class Cache(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, unique=True, nullable=False)
    answer = db.Column(db.Text)

# create tables if not exist
with app.app_context():
    db.create_all()

# user loader for flask-login
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# authentication routes
@app.route('/login')
def login():
    redirect_uri = url_for('authorize', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route('/authorize')
def authorize():
    token = google.authorize_access_token()
    resp = google.get('userinfo')
    userinfo = resp.json()
    google_id = userinfo['id']
    user = User.query.filter_by(google_id=google_id).first()
    if not user:
        user = User(google_id=google_id, name=userinfo.get('name'), email=userinfo.get('email'))
        db.session.add(user)
        db.session.commit()
    login_user(user)
    return redirect(url_for('home'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))
@app.route('/chat', methods=['POST'])
def chat():
    """
    Endpoint to handle chat messages. Login is optional; history recorded if logged in.
    """
    data = request.get_json()
    if not data or 'message' not in data:
        return jsonify({'error': 'Invalid request. Please provide a message.'}), 400

    user_input = data['message']
    # check cache first
    hit = Cache.query.filter_by(question=user_input).first()
    if hit:
        # still record in user history
        if current_user.is_authenticated:
            chat_item = Chat(user_id=current_user.id, question=user_input, answer=hit.answer)
            db.session.add(chat_item)
            db.session.commit()
        return jsonify({'response': hit.answer})
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=user_input,
            config={"system_instruction": SYSTEM_PROMPT}
        )
        answer_text = response.text
        # save to cache
        cache_item = Cache(question=user_input, answer=answer_text)
        db.session.add(cache_item)
        # persist chat if logged in
        if current_user.is_authenticated:
            chat_item = Chat(user_id=current_user.id, question=user_input, answer=answer_text)
            db.session.add(chat_item)
        db.session.commit()
        return jsonify({'response': answer_text})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/', methods=['GET'])
def home():
    # dynamic homepage with login/logout and history link
    logged_in = current_user.is_authenticated
    name = current_user.name if logged_in else ''
    if logged_in:
        topbar = f'Welcome, {name} <a href="/history">History</a> <a href="/logout">Logout</a>'
    else:
        topbar = '<a href="/login">Login with Google</a>'
    return f'''
<script>var loggedIn = {'true' if logged_in else 'false'};</script>
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>UriosPath AI Chat</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'Inter', sans-serif; margin: 0; padding: 0; background: #f8f9fa; color: #333; height: 100vh; overflow: hidden; }}
    .app {{ display: flex; height: 100vh; }}
    .sidebar {{ width: 260px; background: #1a1a1a; color: white; padding: 1rem; overflow-y: auto; transition: width 0.3s; }}
    .sidebar.collapsed {{ width: 60px; }}
    .sidebar h3 {{ margin: 0 0 1rem 0; font-size: 1.2rem; }}
    .sidebar .chat-item {{ padding: 0.5rem; margin: 0.25rem 0; background: #333; border-radius: 4px; cursor: pointer; }}
    .sidebar .chat-item:hover {{ background: #444; }}
    .sidebar .new-chat {{ background: #002366; color: white; border: none; padding: 0.5rem; width: 100%; border-radius: 4px; cursor: pointer; margin-bottom: 1rem; }}
    .sidebar .new-chat:hover {{ background: #003366; }}
    .main {{ flex: 1; display: flex; flex-direction: column; }}
    .chat-area {{ flex: 1; padding: 1rem; overflow-y: auto; }}
    .message {{ margin: 1rem 0; padding: 1rem; border-radius: 8px; max-width: 70%; }}
    .message.user {{ background: #002366; color: white; margin-left: auto; text-align: right; }}
    .message.ai {{ background: white; border: 1px solid #e0e0e0; }}
    .input-area {{ padding: 1rem; background: white; border-top: 1px solid #e0e0e0; }}
    .input-container {{ display: flex; align-items: center; max-width: 600px; margin: 0 auto; }}
    .input-container input {{ flex: 1; padding: 0.75rem 1rem; border: 1px solid #ccc; border-radius: 50px; outline: none; }}
    .input-container button {{ margin-left: 0.5rem; background: #002366; color: white; border: none; padding: 0.75rem; border-radius: 50%; cursor: pointer; }}
    .input-container button:hover {{ background: #003366; }}
    .loading {{ opacity: 0.5; }}
    .typing {{ display: inline-block; }}
    .typing::after {{ content: '...'; animation: typing 1.5s infinite; }}
    @keyframes typing {{ 0%, 60%, 100% {{ opacity: 0; }} 30% {{ opacity: 1; }} }}
    .suggested {{ display: flex; gap: 0.5rem; margin-bottom: 1rem; }}
    .suggested button {{ background: #e0e0e0; border: none; padding: 0.5rem 1rem; border-radius: 20px; cursor: pointer; }}
    .suggested button:hover {{ background: #d0d0d0; }}
    @media (max-width: 768px) {{ .sidebar {{ width: 100%; }} .main {{ display: none; }} }}
  </style>
</head>
<body>
  <div class="app">
    <div class="sidebar" id="sidebar">
      <button class="new-chat" onclick="newChat()">New Chat</button>
      <h3>Chat History</h3>
      <div id="history-list"></div>
    </div>
    <div class="main">
      <div class="chat-area" id="chat-area">
        <div class="suggested">
          <button onclick="sendQuery('Requirements for STEM')">Requirements for STEM</button>
          <button onclick="sendQuery('How much is the exam?')">How much is the exam?</button>
          <button onclick="sendQuery('Enrollment Steps')">Enrollment Steps</button>
        </div>
      </div>
      <div class="input-area">
        <div class="input-container">
          <input type="text" id="query" placeholder="Ask about FSUU Admissions..." />
          <button onclick="sendQuery()">📤</button>
        </div>
      </div>
    </div>
  </div>
  <script>
    let currentChat = [];
    async function loadHistory() {{
      const res = await fetch('/history');
      if (res.ok) {{
        const data = await res.json();
        const list = document.getElementById('history-list');
        list.innerHTML = data.map(c => `<div class="chat-item" onclick="loadChat('${{c.question}}', '${{c.answer}}')">${{c.question.substring(0,30)}}...</div>`).join('');
      }}
    }}
    function loadChat(q, a) {{
      document.getElementById('chat-area').innerHTML = `
        <div class="message user">${{q}}</div>
        <div class="message ai">${{a}}</div>
      `;
    }}
    function newChat() {{
      document.getElementById('chat-area').innerHTML = `
        <div class="suggested">
          <button onclick="sendQuery('Requirements for STEM')">Requirements for STEM</button>
          <button onclick="sendQuery('How much is the exam?')">How much is the exam?</button>
          <button onclick="sendQuery('Enrollment Steps')">Enrollment Steps</button>
        </div>
      `;
      currentChat = [];
    }}
    async function sendQuery(msg) {{
      // login is optional; still allow anonymous queries
      if (!msg) msg = document.getElementById('query').value;
      if (!msg) return;
      document.getElementById('query').value = '';
      const chatArea = document.getElementById('chat-area');
      chatArea.innerHTML += `<div class="message user">${{msg}}</div>`;
      chatArea.innerHTML += `<div class="message ai loading"><span class="typing">Thinking</span></div>`;
      chatArea.scrollTop = chatArea.scrollHeight;
      try {{
        const res = await fetch('/chat', {{
          method: 'POST',
          headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{message: msg}})
        }});
        if (!res.ok) {{
          window.location = '/login?next=/';
          return;
        }}
        const data = await res.json();
        const aiMsg = chatArea.querySelector('.loading');
        aiMsg.classList.remove('loading');
        aiMsg.innerHTML = data.response || JSON.stringify(data);
        chatArea.scrollTop = chatArea.scrollHeight;
        loadHistory();
      }} catch(e) {{
        console.error(e);
      }}
    }}
    document.getElementById('query').addEventListener('keypress', e => {{ if (e.key === 'Enter') sendQuery(); }});
    if (loggedIn) {{ loadHistory(); }}
  </script>
</body>
</html>
''' 

@app.route('/history', methods=['GET'])
@login_required
def history():
    chats = Chat.query.filter_by(user_id=current_user.id).order_by(Chat.timestamp.desc()).all()
    return jsonify([
        {'question': c.question, 'answer': c.answer, 'time': c.timestamp.isoformat()} for c in chats
    ])

@app.route('/models', methods=['GET'])
def list_models():
    try:
        models = client.models.list()
        model_names = [model.name for model in models]
        return jsonify({'models': model_names})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
