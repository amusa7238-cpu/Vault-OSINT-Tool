from flask import Flask, render_template, request, redirect, session
import sqlite3
from cryptography.fernet import Fernet
import os
import hashlib

app = Flask(__name__)
app.secret_key = 'super_secret_hacker_key'

# --- LOAD THE SECURITY KEY ---
with open("secret.key", "rb") as key_file:
    key = key_file.read()
cipher = Fernet(key)

# --- CREATE THE DATABASE TABLE ON STARTUP ---
conn = sqlite3.connect('vault.db')
conn.execute('''
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        content TEXT
    )
''')
conn.commit()
conn.close()


@app.route('/')
def home():
    # 1. Check if user is logged in
    if not session.get('logged_in'):
        return redirect('/login')
        
    # 2. Connect to the database
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    
    # 3. Get all the encrypted notes
    cursor.execute("SELECT * FROM notes")
    encrypted_notes = cursor.fetchall()
    
    # 4. Decrypt them so the HTML can read them
    all_notes = []
    for note in encrypted_notes:
        decrypted_title = cipher.decrypt(note[1].encode()).decode()
        decrypted_content = cipher.decrypt(note[2].encode()).decode()
        all_notes.append((note[0], decrypted_title, decrypted_content))
        
    conn.close()
    
    # 5. Send them to the HTML file
    return render_template('index.html', notes=all_notes)


@app.route('/add', methods=['POST'])
def add_note():
    # Check if user is logged in
    if not session.get('logged_in'):
        return redirect('/login')
        
    # 1. Get the data from the HTML form
    raw_title = request.form['title']
    raw_content = request.form['content']
    
    # 2. Encrypt it immediately
    note_title = cipher.encrypt(raw_title.encode()).decode()
    note_content = cipher.encrypt(raw_content.encode()).decode()
    
    # 3. Save the encrypted gibberish to the database
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (note_title, note_content))
    conn.commit()
    conn.close()
    
    # 4. Refresh the page
    return redirect('/')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form['password']
        password_bytes = password.encode()
        hashed_input = hashlib.sha256(password_bytes).hexdigest()
        
        # Read the saved master hash
        with open("master.hash", "r") as f:
            saved_hash = f.read()
            
        if hashed_input == saved_hash:
            session['logged_in'] = True
            return redirect('/')
        else:
            return "ACCESS DENIED. <a href='/login'>Try again</a>"
            
    return render_template('login.html')


if __name__ == '__main__':
    app.run(debug=True)