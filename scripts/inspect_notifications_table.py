import sqlite3

def main():
    conn = sqlite3.connect('sentry.db')
    cur = conn.cursor()
    print('Columns in notifications:')
    for row in cur.execute("PRAGMA table_info('notifications')"):
        print(row)
    conn.close()

if __name__ == '__main__':
    main()
