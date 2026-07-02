import sqlite3

conn = sqlite3.connect("database/chapterly.db")
cursor = conn.cursor()

cursor.execute("""
ALTER TABLE wishlist
ADD COLUMN total_pages INTEGER
""")

conn.commit()
conn.close()

print("Wishlist table updated successfully!")