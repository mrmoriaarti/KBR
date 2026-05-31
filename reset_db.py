import os
from kivymd.app import MDApp


class _Probe(MDApp):
    def build(self):
        return None


def main():
    app = _Probe()
    db_path = os.path.join(app.user_data_dir, "parking.db")
    if os.path.exists(db_path):
        os.remove(db_path)
        print("Видалено:", db_path)
    else:
        print("Файл бази не знайдено:", db_path)


if __name__ == "__main__":
    main()
