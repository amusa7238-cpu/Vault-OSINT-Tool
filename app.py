from flask import Flask, render_template, request, redirect, session
import sqlite3
from cryptography.fernet import Fernet
import os
import hashlib

app = Flask(__name__)
app.secret_key = 'super_secret_hacker_key'

# --- SETUP UPLOAD FOLDER ---
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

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
        content TEXT,
        filename TEXT
    )
''')
conn.commit()
conn.close()


@app.route('/')
def home():
    if not session.get('logged_in'):
        return redirect('/login')
        
    # 1. Get the search query from the URL
    search_query = request.args.get('search', '').lower()
    
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes")
    encrypted_notes = cursor.fetchall()
    conn.close()
    
    all_notes = []
    for note in encrypted_notes:
        decrypted_title = cipher.decrypt(note[1].encode()).decode()
        decrypted_content = cipher.decrypt(note[2].encode()).decode()
        
        # 2. Filter: If search is empty OR the word is in title/content
        if search_query == "" or search_query in decrypted_title.lower() or search_query in decrypted_content.lower():
            all_notes.append((note[0], decrypted_title, decrypted_content, note[3]))
            
    # 3. Send both notes and the search term to the HTML
    return render_template('index.html', notes=all_notes, search=search_query)


@app.route('/add', methods=['POST'])
def add_note():
    if not session.get('logged_in'):
        return redirect('/login')
        
    raw_title = request.form['title']
    raw_content = request.form['content']
    
    note_title = cipher.encrypt(raw_title.encode()).decode()
    note_content = cipher.encrypt(raw_content.encode()).decode()
    
    file = request.files['file']
    filename = ""
    if file and file.filename != '':
        filename = file.filename
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    cursor.execute("INSERT INTO notes (title, content, filename) VALUES (?, ?, ?)", (note_title, note_content, filename))
    conn.commit()
    conn.close()
    
    return redirect('/')

@app.route('/delete/<int:note_id>')
def delete_note(note_id):
    if not session.get('logged_in'):
        return redirect('/login')
        
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    
    # 1. Look up the note to find out if it has an attachment
    cursor.execute("SELECT filename FROM notes WHERE id = ?", (note_id,))
    result = cursor.fetchone()
    
    if result:
        filename = result[0]
        # 2. If there is an attachment, delete the physical file from the hard drive
        if filename:
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            if os.path.exists(file_path):
                os.remove(file_path)
                
    # 3. Delete the note from the database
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
        
        # 1. Get the old filename from the database
        cursor.execute("SELECT filename FROM notes WHERE id = ?", (note_id,))
        old_filename = cursor.fetchone()[0]
        
        # 2. Check if a new file was uploaded
        file = request.files.get('file')
        if file and file.filename != '':
            # If yes, save the new file
            new_filename = file.filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], new_filename))
            # And delete the old file to save space
            if old_filename:
                old_file_path = os.path.join(app.config['UPLOAD_FOLDER'], old_filename)
                if os.path.exists(old_file_path):
                    os.remove(old_file_path)
            # Set the filename to the new one
            final_filename = new_filename
        else:
            # If no new file, keep the old filename
            final_filename = old_filename
            
        # 3. Update the note with the new text and the correct filename
        cursor.execute("UPDATE notes SET title = ?, content = ?, filename = ? WHERE id = ?", 
                       (enc_title, enc_content, final_filename, note_id))
        conn.commit()
        conn.close()
        return redirect('/')
        
    else:
        cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
        encrypted_note = cursor.fetchone()
        conn.close()
        
        dec_title = cipher.decrypt(encrypted_note[1].encode()).decode()
        dec_content = cipher.decrypt(encrypted_note[2].encode()).decode()
        
        return render_template('edit.html', note=(encrypted_note[0], dec_title, dec_content, encrypted_note[3]))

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


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


if __name__ == '__main__':
    app.run(debug=True)