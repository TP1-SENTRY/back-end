import sqlite3

def main():
    conn = sqlite3.connect('sentry.db')
    cur = conn.cursor()
    try:
        cur.execute("ALTER TABLE notifications ADD COLUMN source_type TEXT;")
        print('Added source_type')
    except Exception as e:
        print('source_type add error:', e)
    try:
        cur.execute("ALTER TABLE notifications ADD COLUMN source_id TEXT;")
        print('Added source_id')
    except Exception as e:
        print('source_id add error:', e)
    conn.commit()
    conn.close()

if __name__ == '__main__':
    main()
