import sqlite3
import os
from datetime import datetime

_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parking.db")
DEFAULT_TOTAL_SPOTS = 50

_CYR_TO_LAT = {
    "А": "A", "В": "B", "Е": "E", "І": "I", "К": "K", "М": "M",
    "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T", "Х": "X",
    "У": "Y", "Ї": "I",
}


def set_db_path(directory):
    global _DB_PATH
    os.makedirs(directory, exist_ok=True)
    _DB_PATH = os.path.join(directory, "parking.db")


def get_connection():
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(total_spots=DEFAULT_TOTAL_SPOTS):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS Owners (
            owner_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone     TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS Cars (
            car_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            plate    TEXT NOT NULL UNIQUE,
            brand    TEXT,
            owner_id INTEGER,
            FOREIGN KEY (owner_id) REFERENCES Owners(owner_id) ON DELETE SET NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS Access_Logs (
            log_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            car_id     INTEGER,
            plate_read TEXT NOT NULL,
            direction  TEXT NOT NULL CHECK (direction IN ('in','out')),
            allowed    INTEGER NOT NULL,
            ts         TEXT NOT NULL,
            FOREIGN KEY (car_id) REFERENCES Cars(car_id) ON DELETE SET NULL)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS Parking_Status (
            id          INTEGER PRIMARY KEY CHECK (id = 1),
            total_spots INTEGER NOT NULL,
            free_spots  INTEGER NOT NULL)""")
    cur.execute("CREATE TABLE IF NOT EXISTS Meta (key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("SELECT COUNT(*) AS c FROM Parking_Status")
    if cur.fetchone()["c"] == 0:
        cur.execute("INSERT INTO Parking_Status (id, total_spots, free_spots) VALUES (1,?,?)",
                    (total_spots, total_spots))
    conn.commit()
    conn.close()


def add_owner(full_name, phone=""):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("INSERT INTO Owners (full_name, phone) VALUES (?,?)", (full_name, phone))
    conn.commit(); oid = cur.lastrowid; conn.close()
    return oid


def add_car(plate, brand="", owner_name="", phone=""):
    plate = normalize_plate(plate)
    owner_id = add_owner(owner_name, phone) if owner_name else None
    conn = get_connection(); cur = conn.cursor()
    cur.execute("INSERT INTO Cars (plate, brand, owner_id) VALUES (?,?,?)",
                (plate, brand, owner_id))
    conn.commit(); cid = cur.lastrowid; conn.close()
    return cid


def find_car_by_plate(plate):
    plate = normalize_plate(plate)
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""SELECT c.car_id,c.plate,c.brand,o.full_name AS owner,o.phone
                   FROM Cars c LEFT JOIN Owners o ON c.owner_id=o.owner_id
                   WHERE c.plate=?""", (plate,))
    row = cur.fetchone(); conn.close()
    return row


def list_cars():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""SELECT c.car_id,c.plate,c.brand,o.full_name AS owner,o.phone
                   FROM Cars c LEFT JOIN Owners o ON c.owner_id=o.owner_id
                   ORDER BY c.plate""")
    rows = cur.fetchall(); conn.close()
    return rows


def delete_car(car_id):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("DELETE FROM Cars WHERE car_id=?", (car_id,))
    conn.commit(); conn.close()


def add_log(car_id, plate_read, direction, allowed):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""INSERT INTO Access_Logs (car_id,plate_read,direction,allowed,ts)
                   VALUES (?,?,?,?,?)""",
                (car_id, plate_read, direction, 1 if allowed else 0,
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit(); conn.close()


def list_logs(limit=100):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""SELECT l.log_id,l.plate_read,l.direction,l.allowed,l.ts,
                          c.brand,o.full_name AS owner
                   FROM Access_Logs l
                   LEFT JOIN Cars c ON l.car_id=c.car_id
                   LEFT JOIN Owners o ON c.owner_id=o.owner_id
                   ORDER BY l.log_id DESC LIMIT ?""", (limit,))
    rows = cur.fetchall(); conn.close()
    return rows


def get_status():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT total_spots,free_spots FROM Parking_Status WHERE id=1")
    row = cur.fetchone(); conn.close()
    return row


def set_total_spots(total):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT total_spots,free_spots FROM Parking_Status WHERE id=1")
    row = cur.fetchone()
    occupied = row["total_spots"] - row["free_spots"]
    new_free = max(0, total - occupied)
    cur.execute("UPDATE Parking_Status SET total_spots=?,free_spots=? WHERE id=1",
                (total, new_free))
    conn.commit(); conn.close()


def change_free_spots(delta):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT total_spots,free_spots FROM Parking_Status WHERE id=1")
    row = cur.fetchone()
    new_free = row["free_spots"] + delta
    if new_free < 0 or new_free > row["total_spots"]:
        conn.close(); return False
    cur.execute("UPDATE Parking_Status SET free_spots=? WHERE id=1", (new_free,))
    conn.commit(); conn.close()
    return True


def clear_logs():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("DELETE FROM Access_Logs")
    conn.commit(); conn.close()


def reset_occupancy():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("UPDATE Parking_Status SET free_spots = total_spots WHERE id = 1")
    conn.commit(); conn.close()


def get_meta(key, default=None):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("SELECT value FROM Meta WHERE key=?", (key,))
    row = cur.fetchone(); conn.close()
    return row["value"] if row else default


def set_meta(key, value):
    conn = get_connection(); cur = conn.cursor()
    cur.execute("INSERT INTO Meta (key,value) VALUES (?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
    conn.commit(); conn.close()


def normalize_plate(plate):
    result = []
    for ch in plate.upper():
        ch = _CYR_TO_LAT.get(ch, ch)
        if ch.isalnum():
            result.append(ch)
    return "".join(result)
