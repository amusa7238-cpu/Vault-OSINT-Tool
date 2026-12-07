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
    # Check if user is logged in
    if not session.get('logged_in'):
        return redirect('/login')
        
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes")
    encrypted_notes = cursor.fetchall()
    
    all_notes = []
    for note in encrypted_notes:
        decrypted_title = cipher.decrypt(note[1].encode()).decode()
        decrypted_content = cipher.decrypt(note[2].encode()).decode()
        all_notes.append((note[0], decrypted_title, decrypted_content))
        
    conn.close()
    return render_template('index.html', notes=all_notes)


@app.route('/add', methods=['POST'])
def add_note():
    if not session.get('logged_in'):
        return redirect('/login')
        
    raw_title = request.form['title']
    raw_content = request.form['content']
    
    note_title = cipher.encrypt(raw_title.encode()).decode()
    note_content = cipher.encrypt(raw_content.encode()).decode()
    
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (note_title, note_content))
    conn.commit()
    conn.close()
    return redirect('/')


@app.route('/delete/<int:note_id>')
def delete_note(note_id):
    if not session.get('logged_in'):
        return redirect('/login')
        
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    return redirect('/')


@app.route('/edit/<int:note_id>', methods=['GET', 'POST'])
def edit_note(note_id):
    if not session.get('logged_in'):
        return redirect('/login')
        
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    
    if request.method == 'POST':
        new_title = request.form['title']
        new_content = request.form['content']
        
        enc_title = cipher.encrypt(new_title.encode()).decode()
        enc_content = cipher.encrypt(new_content.encode()).decode()
        
        cursor.execute("UPDATE notes SET title = ?, content = ? WHERE id = ?", (enc_title, enc_content, note_id))
        conn.commit()
        conn.close()
        return redirect('/')
        
    else:
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        encrypted_note = cursor.fetchone()
        conn.close()
        
        dec_title = cipher.decrypt(encrypted_note[1].encode()).decode()
        dec_content = cipher.decrypt(encrypted_note[2].encode()).decode()
        
        return render_template('edit.html', note=(encrypted_note[0], dec_title, dec_content))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form['password']
        password_bytes = password.encode()
        hashed_input = hashlib.sha256(password_bytes).hexdigest()
        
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