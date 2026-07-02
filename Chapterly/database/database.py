import sqlite3

conn = sqlite3.connect("database/chapterly.db")

cursor = conn.cursor()

# USERS TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL,

    email TEXT UNIQUE NOT NULL,

    password TEXT NOT NULL

)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS reading_goal (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER,

    monthly_goal INTEGER

)
""")

# BOOKS TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS books (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER,

    title TEXT NOT NULL,

    author TEXT,

    total_pages INTEGER,

    current_page INTEGER DEFAULT 0

)
""")
try:

    cursor.execute("""
    ALTER TABLE books
    ADD COLUMN cover_url TEXT
    """)

except sqlite3.OperationalError:

    pass

cursor.execute("""
CREATE TABLE IF NOT EXISTS reading_sessions (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    book_id INTEGER,

    minutes_read INTEGER,

    pages_read INTEGER,

    session_date TEXT

)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS achievements (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    title TEXT,

    description TEXT
)
""")
CREATE TABLE wishlist (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER,

    title TEXT,

    author TEXT,

    cover_url TEXT

);

conn.commit()

conn.close()

print("Database created successfully")