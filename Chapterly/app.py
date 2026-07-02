from flask import Flask, render_template, request, redirect, url_for
from datetime import date, datetime, timedelta
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

import sqlite3
import requests

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("index.html")


# ---------------- LOGIN ---------------- #

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database/chapterly.db")

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT * FROM users
            WHERE email = ?
            """,
            (email,)
        )

        user = cursor.fetchone()

        conn.close()

        # User exists
        if user:

            stored_password = user[3]

            if check_password_hash(
                stored_password,
                password
            ):

                return redirect(url_for("dashboard"))

            else:

                return """
                Wrong password.
                <br><br>
                <a href='/login'>Try Again</a>
                """

        # User does not exist
        return """
        No account found.
        <br><br>
        <a href='/register'>Register Here</a>
        """

    return render_template("login.html")


# ---------------- REGISTER ---------------- #

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]

        email = request.form["email"]

        password = generate_password_hash(
            request.form["password"]
        )

        conn = sqlite3.connect(
            "database/chapterly.db"
        )

        cursor = conn.cursor()

        try:

            cursor.execute(
                """
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, password)
            )

            conn.commit()

        except sqlite3.IntegrityError:

            conn.close()

            return """
            Email already registered.
            <br><br>
            <a href='/login'>Go To Login</a>
            """

        conn.close()

        return """
        Registration Successful!
        <br><br>
        <a href='/login'>Login Now</a>
        """

    return render_template("register.html")


# ---------------- DASHBOARD ---------------- #

@app.route("/dashboard")
def dashboard():

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    # ---------------- BOOKS ----------------

    cursor.execute(
        """
        SELECT id,
               title,
               author,
               current_page,
               total_pages,
               cover_url
        FROM books
        """
    )

    raw_books = cursor.fetchall()
    print("RAW BOOKS:")
    for book in raw_books:
        print(book)

    current_books = []

    completed_books = []

    for book in raw_books:

        print("Processing:", book)

        current_page = int(book[3] or 0)
        total_pages = int(book[4] or 0)

        if total_pages > 0:

            progress = round(
                (current_page / total_pages) * 100,
                1
            )

        else:

            progress = 0

        book_data = (

            book[0],

            book[1],

            book[2],

            current_page,

            total_pages,

            progress,

            book[5]

        )

        if total_pages > 0 and current_page >= total_pages:

            completed_books.append(book_data)

        else:

            current_books.append(book_data)

    print("Current:", len(current_books))
    print("Completed:", len(completed_books))
    total_books = len(current_books) + len(completed_books)

    finished_books = len(completed_books)

    # ---------------- READING TIME ----------------

    cursor.execute(
        """
        SELECT SUM(minutes_read)
        FROM reading_sessions
        """
    )

    total_minutes = cursor.fetchone()[0]

    if total_minutes is None:
        total_minutes = 0

    total_hours = round(
        total_minutes / 60,
        1
    )

    # ---------------- READING PACE ----------------

    cursor.execute(
        """
        SELECT
            SUM(pages_read),
            SUM(minutes_read)
        FROM reading_sessions
        """
    )

    result = cursor.fetchone()

    total_pages_read = result[0]
    total_minutes_read = result[1]

    if total_pages_read and total_minutes_read:

        reading_pace = round(
            total_pages_read /
            (total_minutes_read / 60),
            1
        )

    else:

        reading_pace = 0
    # ---------------- TOTAL PAGES READ ----------------

    cursor.execute(
        """
        SELECT SUM(pages_read)
        FROM reading_sessions
        """
    )

    total_pages_read = cursor.fetchone()[0]

    if total_pages_read is None:
        total_pages_read = 0

    # ---------------- STREAK ----------------

    cursor.execute(
        """
        SELECT DISTINCT session_date
        FROM reading_sessions
        ORDER BY session_date DESC
        """
    )

    dates = cursor.fetchall()

    reading_dates = []

    for row in dates:

        reading_dates.append(
            datetime.strptime(
                row[0],
                "%Y-%m-%d"
            ).date()
        )

    streak = 0

    current_day = date.today()

    while current_day in reading_dates:

        streak += 1

        current_day = (
            current_day -
            timedelta(days=1)
        )
    
    # ---------------- ACHIEVEMENTS ----------------

    achievements = []

    # Books

    if total_books >= 1:
        achievements.append(
            "📚 First Book Added"
        )

    if total_books >= 5:
        achievements.append(
            "📚 Library Builder"
        )

    # Streaks

    if streak >= 3:
        achievements.append(
            "🔥 3 Day Streak"
        )

    if streak >= 7:
        achievements.append(
            "🔥 7 Day Streak"
        )

    # Reading Time

    if total_hours >= 1:
        achievements.append(
            "⏱ First Hour Reader"
        )

    if total_hours >= 10:
        achievements.append(
            "⏱ 10 Hour Reader"
        )

    # Pages

    if total_pages_read >= 100:
        achievements.append(
            "📖 First 100 Pages"
        )

    if total_pages_read >= 500:
        achievements.append(
            "📖 Page Turner (500 Pages)"
        )

    # Finished Books

    finished_books = len(completed_books)

    if finished_books >= 1:
        achievements.append(
            "🏁 First Book Finished"
        )

    if finished_books >= 5:
        achievements.append(
            "🏆 Reading Champion"
    )

# ---------------- MONTHLY GOAL ----------------

    cursor.execute(
        """
        SELECT monthly_goal
        FROM reading_goal
        WHERE user_id = 1
        """
    )

    result = cursor.fetchone()

    if result is not None:

        monthly_goal = result[0]

    else:

        monthly_goal = 0

    if monthly_goal > 0:

        goal_progress = round(
            (total_pages_read / monthly_goal) * 100,
            1
        )

        if goal_progress > 100:
            goal_progress = 100

    else:

        goal_progress = 0
    cursor.execute(
    """
    SELECT *
    FROM reading_goal
    """
    )

    print(cursor.fetchall())
    continue_book = None

    cursor.execute(
        """
        SELECT
            books.id,
            books.title,
            books.author,
            books.current_page,
            books.total_pages,
            books.cover_url
        FROM books
        JOIN reading_sessions
        ON books.id = reading_sessions.book_id
        WHERE books.current_page < books.total_pages
        ORDER BY reading_sessions.id DESC
        LIMIT 1
        """
    )

    row = cursor.fetchone()

    if row:

        progress = round(

            (row[3] / row[4]) * 100,

            1

        )

        continue_book = (

            row[0],

            row[1],

            row[2],

            row[3],

            row[4],

            progress,

            row[5]

        )

    elif current_books:

        continue_book = current_books[0]


    # ---------------- READING INSIGHTS ----------------

    cursor.execute("""
    SELECT COUNT(*)
    FROM reading_sessions
    """)

    total_sessions = cursor.fetchone()[0]

    if total_sessions > 0:

        avg_session = round(
            total_minutes / total_sessions,
            1
        )

        avg_pages = round(
            total_pages_read / total_sessions,
            1
        )

    else:

        avg_session = 0
        avg_pages = 0


    cursor.execute("""
    SELECT title, total_pages
    FROM books
    ORDER BY total_pages DESC
    LIMIT 1
    """)

    longest_book = cursor.fetchone()


    cursor.execute("""
    SELECT
        books.author,
        SUM(reading_sessions.pages_read) AS pages
    FROM reading_sessions
    JOIN books
    ON reading_sessions.book_id = books.id
    GROUP BY books.author
    ORDER BY pages DESC
    LIMIT 1
    """)

    fav_author = cursor.fetchone()

    # ---------------- HEATMAP ----------------


    from datetime import timedelta

    cursor.execute("""
    SELECT
        session_date,
        SUM(minutes_read)
    FROM reading_sessions
    GROUP BY session_date
    """)

    rows = cursor.fetchall()

    reading = {}

    for row in rows:

        reading[row[0]] = row[1]

    today = date.today()

    heatmap = []

    for i in range(364, -1, -1):

        day = today - timedelta(days=i)

        minutes = reading.get(str(day), 0)

        if minutes == 0:

            level = 0

        elif minutes <= 15:

            level = 1

        elif minutes <= 30:

            level = 2

        elif minutes <= 60:

            level = 3

        else:

            level = 4

        heatmap.append({

            "date": str(day),

            "minutes": minutes,

            "level": level

        })
    cursor.execute("""

    SELECT

    id,

    title,

    author,

    cover_url

    FROM wishlist

    ORDER BY id DESC

    """)

    wishlist = cursor.fetchall()


    conn.close()


    return render_template(

        "dashboard.html",

        current_books=current_books,

        completed_books=completed_books,

        continue_book=continue_book,

        total_books=total_books,

        total_hours=total_hours,

        reading_pace=reading_pace,

        streak=streak,

        achievements=achievements,

        monthly_goal=monthly_goal,

        goal_progress=goal_progress,

        total_pages_read=total_pages_read,

        total_sessions=total_sessions,

        avg_session=avg_session,

        avg_pages=avg_pages,

        longest_book=longest_book,

        fav_author=fav_author,

        heatmap=heatmap,

        wishlist=wishlist
    )
@app.route("/wishlist", methods=["POST"])
def wishlist():

    title = request.form["title"]
    author = request.form["author"]
    cover = request.form["cover_url"]
    total_pages = request.form.get("total_pages", 0)

    if not total_pages:

        total_pages = 0

    # NEW
    search_query = request.form["search_query"]

    conn = sqlite3.connect("database/chapterly.db")
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO wishlist
    (
        user_id,
        title,
        author,
        cover_url,
        total_pages
    )

    VALUES
    (
        ?, ?, ?, ?, ?
    )
    """,

    (
        1,
        title,
        author,
        cover,
        total_pages
    ))

    conn.commit()
    conn.close()

    # Search again so the same results stay visible
    response = requests.get(
        "https://openlibrary.org/search.json",
        params={"q": search_query},
        timeout=10
    )

    data = response.json()

    books = data.get("docs", [])[:10]

    return render_template(
        "search_results.html",
        books=books,
        search_query=search_query
    )

@app.route("/add_book", methods=["GET", "POST"])
def add_book():

    if request.method == "POST":

        title = request.form["title"]
        author = request.form["author"]
        pages = request.form["pages"]

        conn = sqlite3.connect(
            "database/chapterly.db"
        )

        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO books
            (
                user_id,
                title,
                author,
                total_pages
            )

            VALUES (?, ?, ?, ?)
            """,
            (
                1,
                title,
                author,
                pages
            )
        )

        conn.commit()

        conn.close()

        return redirect(url_for("dashboard"))

    return render_template(
        "add_book.html"
    )
@app.route(
    "/goal",
    methods=["GET", "POST"]
)
def goal():

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    if request.method == "POST":

        goal = request.form["goal"]

        cursor.execute(
            """
            SELECT *
            FROM reading_goal
            WHERE user_id = 1
            """
        )

        existing = cursor.fetchone()

        if existing:

            cursor.execute(
                """
                UPDATE reading_goal
                SET monthly_goal = ?
                WHERE user_id = 1
                """,
                (goal,)
            )

        else:

            cursor.execute(
                """
                INSERT INTO reading_goal
                (
                    user_id,
                    monthly_goal
                )
                VALUES (?, ?)
                """,
                (
                    1,
                    goal
                )
            )

        conn.commit()

        conn.close()

        return redirect(
            url_for("dashboard")
        )

    conn.close()

    return render_template(
        "goal.html"
    )
@app.route(
    "/search_book",
    methods=["GET", "POST"]
)
def search_book():

    if request.method == "POST":

        title = request.form["title"]

        response = requests.get(
            "https://openlibrary.org/search.json",
            params={"q": title}
        )

        data = response.json()

        books = data.get(
            "docs",
            []
        )[:10]

        return render_template(
            "search_results.html",
            books=books,
            search_query=title
        )
        

    return render_template(
        "search_book.html"
    )
@app.route(
    "/add_book_api",
    methods=["POST"]
)
def add_book_api():

    title = request.form["title"]

    author = request.form["author"]

    cover_url = request.form["cover_url"]

    return render_template(
        "add_book_api.html",
        title=title,
        author=author,
        cover_url=cover_url
    )
@app.route(
    "/save_api_book",
    methods=["POST"]
)
def save_api_book():

    title = request.form["title"]

    author = request.form["author"]

    pages = request.form["pages"]
    cover_url = request.form["cover_url"]

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO books
        (
            user_id,
            title,
            author,
            total_pages,
            cover_url
        )

        VALUES (?, ?, ?, ?, ?)
        """,
        (
            1,
            title,
            author,
            pages,
            cover_url
        )
    )

    conn.commit()

    conn.close()

    return redirect(
        url_for("dashboard")
    )
@app.route("/book/<int:book_id>")
def book_details(book_id):

    conn = sqlite3.connect("database/chapterly.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM books
        WHERE id = ?
    """, (book_id,))

    book = cursor.fetchone()

    # Progress
    if book[4] > 0:
        progress = round(
            (book[5] / book[4]) * 100,
            1
        )
    else:
        progress = 0

    # Total reading time
    cursor.execute("""
        SELECT SUM(minutes_read)
        FROM reading_sessions
        WHERE book_id = ?
    """, (book_id,))

    total_minutes = cursor.fetchone()[0]

    if total_minutes is None:
        total_minutes = 0

    total_hours = round(total_minutes / 60, 1)

    # Number of sessions
    cursor.execute("""
        SELECT COUNT(*)
        FROM reading_sessions
        WHERE book_id = ?
    """, (book_id,))

    sessions = cursor.fetchone()[0]

    pages_left = max(0, book[4] - book[5])

    conn.close()

    return render_template(
        "book.html",
        book=book,
        progress=progress,
        total_hours=total_hours,
        sessions=sessions,
        pages_left=pages_left
    )
@app.route("/start_reading/<int:book_id>")
def start_reading(book_id):

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT title
        FROM books
        WHERE id = ?
        """,
        (book_id,)
    )

    title = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "start_reading.html",
        title=title,
        book_id=book_id
    )

@app.route(
    "/save_session/<int:book_id>",
    methods=["POST"]
)
def save_session(book_id):

    minutes_read = int(
        request.form["minutes_read"]
    )

    current_page = int(
        request.form["current_page"]
    )

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    # Get previous page

    cursor.execute(
        """
        SELECT current_page
        FROM books
        WHERE id = ?
        """,
        (book_id,)
    )

    previous_page = cursor.fetchone()[0]

    # Get total pages

    cursor.execute(
        """
        SELECT total_pages
        FROM books
        WHERE id = ?
        """,
        (book_id,)
    )

    total_pages = cursor.fetchone()[0]

    # Validation

    if current_page < previous_page:

        conn.close()

        return """
        Current page cannot be less than
        your previous progress.
        <br><br>
        <a href='javascript:history.back()'>
        Go Back
        </a>
        """

    if current_page > total_pages:

        conn.close()

        return """
        Current page cannot exceed
        total book pages.
        <br><br>
        <a href='javascript:history.back()'>
        Go Back
        </a>
        """

    pages_read = (
        current_page -
        previous_page
    )

    cursor.execute(
        """
        INSERT INTO reading_sessions
        (
            book_id,
            minutes_read,
            pages_read,
            session_date
        )

        VALUES (?, ?, ?, ?)
        """,
        (
            book_id,
            minutes_read,
            pages_read,
            str(date.today())
        )
    )

    cursor.execute(
        """
        UPDATE books
        SET current_page = ?
        WHERE id = ?
        """,
        (
            current_page,
            book_id
        )
    )

    conn.commit()

    conn.close()

    return """
    <h1>
    Session Saved Successfully 🎉
    </h1>

    <a href='/dashboard'>
        Return To Dashboard
    </a>
    """

@app.route(
    "/session_summary/<int:book_id>",
    methods=["POST"]
)
def session_summary(book_id):

    minutes_read = request.form[
        "minutes_read"
    ]

    return render_template(
        "session_summary.html",
        minutes_read=minutes_read,
        book_id=book_id
    )

@app.route("/activity")
def activity():

    conn = sqlite3.connect(
        "database/chapterly.db"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            session_date,
            SUM(minutes_read)
        FROM reading_sessions
        GROUP BY session_date
        ORDER BY session_date
        """
    )

    data = cursor.fetchall()

    conn.close()

    dates = []
    minutes = []

    for row in data:

        dates.append(row[0])

        minutes.append(row[1])

    return render_template(
        "activity.html",
        dates=dates,
        minutes=minutes
    )
@app.route("/test_goal")
def test_goal():

    conn = sqlite3.connect("database/chapterly.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM reading_goal"
    )

    data = cursor.fetchall()

    conn.close()

    return str(data)
@app.route("/test_books")
def test_books():

    conn = sqlite3.connect("database/chapterly.db")
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            title,
            author,
            total_pages,
            current_page,
            cover_url
        FROM books
    """)

    books = cursor.fetchall()

    conn.close()

    return str(books)
@app.route("/start_wishlist/<int:wishlist_id>")
def start_wishlist(wishlist_id):

    conn = sqlite3.connect("database/chapterly.db")
    cursor = conn.cursor()

    # Get the wishlist book
    cursor.execute("""
        SELECT
        title,
        author,
        cover_url,
        total_pages
        FROM wishlist
        WHERE id = ?
    """, (wishlist_id,))

    book = cursor.fetchone()

    if book is None:

        conn.close()

        return "Book not found."

    # Add the book to your library
    cursor.execute("""
        INSERT INTO books
        (
            user_id,
            title,
            author,
            total_pages,
            cover_url
        )

        VALUES (?, ?, ?, ?, ?)
    """, (
        1,
        book[0],
        book[1],
        book[3],
        book[2]
    ))

    # Get the ID of the new book
    new_book_id = cursor.lastrowid

    # Remove it from wishlist
    cursor.execute("""
        DELETE FROM wishlist
        WHERE id = ?
    """, (wishlist_id,))

    conn.commit()
    conn.close()

    return redirect(
        url_for(
            "start_reading",
            book_id=new_book_id
        )
    )

if __name__ == "__main__":
    app.run(debug=True)
