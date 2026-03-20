import sqlite3

DB_NAME = "test.db"

def connect_db():
    return sqlite3.connect(DB_NAME)


def create_table():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL
    )
    """)

    conn.commit()
    conn.close()
    print("✅ Table created")


def insert_data():
    conn = connect_db()
    cursor = conn.cursor()

    users = [
        ("Alice", "alice@example.com"),
        ("Bob", "bob@example.com"),
    ]

    cursor.executemany(
        "INSERT INTO users (name, email) VALUES (?, ?)", users
    )

    conn.commit()
    conn.close()
    print("✅ Sample data inserted")


def view_tables():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()

    print("📦 Tables in DB:")
    for table in tables:
        print("-", table[0])

    conn.close()


def read_data():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM users")
    rows = cursor.fetchall()

    print("📄 Users data:")
    for row in rows:
        print(row)

    conn.close()


def main():
    create_table()
    view_tables()
    insert_data()
    read_data()


if __name__ == "__main__":
    main()