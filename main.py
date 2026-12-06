import os
import hashlib
import sqlite3
from cryptography.fernet import Fernet
# --- KEY MANAGEMENT ---
import os.path

if os.path.exists("secret.key"):
    # If the key file exists, load it
    with open("secret.key", "rb") as key_file:
        key = key_file.read()
else:
    # If it doesn't exist, generate a new one and save it
    key = Fernet.generate_key()
    with open("secret.key", "wb") as key_file:
        key_file.write(key)

cipher = Fernet(key)
os.system("color  0a")
print("=" * 50)
print("     VAULT - OSINT Documentation Tool")
print("   Status: ONLINE")
print("   Access: LOCAL ONLY")
print("=" * 50)



print("\n--- VAULT MENU ---")
print("1. Write a new note")
print("2. Read all notes")

choice = input("\nEnter your choice (1 or 2): ")

if choice == "1":
       # Ask the user for a title and content
    note_title = input("Enter note title: ")
    note_content = input("Enter note content: ")
    
    # Connect to the database
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    
    # Insert the new note into the table
    cursor.execute("INSERT INTO notes (title, content) VALUES (?, ?)", (note_title, note_content))
    
    conn.commit()
    conn.close()
    print("[+] Note successfully saved to the database!")

elif choice == "2":
        # Connect to the database
    conn = sqlite3.connect('vault.db')
    cursor = conn.cursor()
    
    # Ask the database for all notes
    cursor.execute("SELECT * FROM notes")
    all_notes = cursor.fetchall()
    
    print("\n=== YOUR NOTES ===")
    
    # Loop through every note it found
    for note in all_notes:
        # note[0] is the ID, note[1] is the title, note[2] is the content
        print(f"ID: {note[0]} | Title: {note[1]}")
        print(f"Content: {note[2]}")
        print("------------------")
        
    conn.close()

else:
    print("Invalid choice.")
# --- SECURITY LOGIN ---
print("\n--- VAULT SECURITY ---")
password = input("Enter Master Password: ")

password_bytes = password.encode()
hashed_password = hashlib.sha256(password_bytes).hexdigest()

print(f"Password Hash: {hashed_password}")
import os.path

# Check if a master password has been created yet
if os.path.exists("master.hash"):
    # The file exists, so ask to log in
    with open("master.hash", "r") as f:
        saved_hash = f.read()
    
    if hashed_password == saved_hash:
        print("\n[+] ACCESS GRANTED. Welcome to Vault.")
    else:
        print("\n[-] ACCESS DENIED. Incorrect password.")
        exit() # This kills the program immediately
else:
    # First time running, so save this password
    with open("master.hash", "w") as f:
        f.write(hashed_password)
    print("\n[+] New Master Password set! Keep it safe.")
    
    # --- DATABASE SETUP ---
# This connects to the database. If 'vault.db' doesn't exist, it creates it.
conn = sqlite3.connect('vault.db')

# A 'cursor' is what actually executes the SQL commands
cursor = conn.cursor()

# This creates a table called 'notes' with 3 columns: id, title, and content
cursor.execute('''
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        content TEXT
    )
''')

# Save the changes and close the connection
conn.commit()
conn.close()

print("[+] Database 'vault.db' is ready.")
