from kivymd.app import MDApp
from kivymd.uix.bottomnavigation import MDBottomNavigation, MDBottomNavigationItem
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField
from kivymd.uix.button import MDRaisedButton, MDIconButton
from kivymd.uix.list import MDList, TwoLineAvatarIconListItem, IconLeftWidget, IconRightWidget
from kivymd.uix.snackbar import Snackbar
from kivymd.uix.toolbar import MDTopAppBar

import database as db
from parking_logic import process_pass

ACTIVE_COLOR = (0.13, 0.59, 0.95, 1)
INACTIVE_COLOR = (0.80, 0.80, 0.80, 1)


def toast(text):
    try:
        Snackbar(text=text, duration=2.5).open()
    except Exception:
        print(text)


class ParkingApp(MDApp):

    def build(self):
        self.title = "Контроль паркінгу"
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.theme_style = "Light"

        db.set_db_path(self.user_data_dir)
        db.init_db()
        self._seed_if_empty()

        self.direction = "in"

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(title="Контроль паркінгу"))

        nav = MDBottomNavigation()
        nav.add_widget(self._tab_status())
        nav.add_widget(self._tab_camera())
        nav.add_widget(self._tab_cars())
        nav.add_widget(self._tab_logs())
        root.add_widget(nav)
        return root

    def _seed_if_empty(self):
        if db.get_meta("seeded") == "1":
            return
        if not db.list_cars():
            db.add_car("AA1234BB", "Toyota Camry", "Іваненко Іван", "+380501112233")
            db.add_car("KA5678CT", "Volkswagen Golf", "Петренко Петро", "+380672224455")
            db.add_car("BC0001AX", "Tesla Model 3", "Скиба Іван", "+380933334466")
        db.set_meta("seeded", "1")

    def _tab_status(self):
        tab = MDBottomNavigationItem(name="status", text="Паркінг", icon="parking")
        scroll = MDScrollView()
        box = MDBoxLayout(orientation="vertical", padding="16dp", spacing="16dp",
                          size_hint_y=None, adaptive_height=True)

        self.card_free = self._stat_card("Вільних місць", "0", "car")
        self.card_occ = self._stat_card("Зайнято", "0", "car-multiple")
        self.card_total = self._stat_card("Всього місць", "0", "garage")
        box.add_widget(self.card_free)
        box.add_widget(self.card_occ)
        box.add_widget(self.card_total)

        cfg = MDCard(orientation="vertical", padding="16dp", spacing="12dp",
                     size_hint_y=None, height="180dp", elevation=2, radius=[16])
        cfg.add_widget(MDLabel(text="Змінити загальну кількість місць",
                               bold=True, font_style="Subtitle1",
                               size_hint_y=None, height="28dp"))
        self.total_field = MDTextField(hint_text="Кількість місць", input_filter="int")
        cfg.add_widget(self.total_field)
        cfg.add_widget(MDRaisedButton(text="Зберегти", on_release=self._save_total,
                                      pos_hint={"center_x": .5}))
        box.add_widget(cfg)

        scroll.add_widget(box)
        tab.add_widget(scroll)
        tab.bind(on_tab_press=lambda *a: self.refresh_status())
        return tab

    def _stat_card(self, title, value, icon):
        card = MDCard(padding=("20dp", "12dp", "20dp", "12dp"),
                      size_hint_y=None, height="100dp", elevation=2, radius=[16])
        row = MDBoxLayout(spacing="18dp")
        row.add_widget(MDIconButton(
            icon=icon, theme_text_color="Custom",
            text_color=self.theme_cls.primary_color,
            icon_size="44dp", disabled=True,
            size_hint=(None, None), size=("56dp", "56dp"),
            pos_hint={"center_y": .5}))
        col = MDBoxLayout(orientation="vertical", adaptive_height=True,
                          pos_hint={"center_y": .5}, spacing="2dp")
        lbl_val = MDLabel(text=value, font_style="H4", bold=True,
                          size_hint_y=None, height="44dp")
        lbl_title = MDLabel(text=title, theme_text_color="Secondary",
                            font_style="Body2", size_hint_y=None, height="22dp")
        col.add_widget(lbl_val)
        col.add_widget(lbl_title)
        row.add_widget(col)
        card.add_widget(row)
        card._value_label = lbl_val
        return card

    def refresh_status(self):
        s = db.get_status()
        free = s["free_spots"]; total = s["total_spots"]; occ = total - free
        self.card_free._value_label.text = str(free)
        self.card_occ._value_label.text = str(occ)
        self.card_total._value_label.text = str(total)
        if not self.total_field.text:
            self.total_field.text = str(total)

    def _save_total(self, *a):
        try:
            total = int(self.total_field.text)
            if total < 1:
                raise ValueError
            db.set_total_spots(total)
            self.refresh_status()
            toast("Оновлено: " + str(total) + " місць")
        except ValueError:
            toast("Введіть коректне число")

    def _tab_camera(self):
        tab = MDBottomNavigationItem(name="camera", text="Камера", icon="camera")
        box = MDBoxLayout(orientation="vertical", padding="16dp", spacing="14dp")

        card = MDCard(orientation="vertical", padding="16dp", spacing="14dp",
                      size_hint_y=None, height="400dp", elevation=2, radius=[16])
        card.add_widget(MDLabel(text="Зчитування номера",
                                font_style="H6", bold=True, size_hint_y=None, height="30dp"))
        self.plate_field = MDTextField(hint_text="Номер авто (напр. AA1234BB)")
        card.add_widget(self.plate_field)

        seg = MDBoxLayout(spacing="10dp", size_hint_y=None, height="48dp")
        self.btn_in = MDRaisedButton(text="В'ЇЗД",
                                     on_release=lambda x: self._set_direction("in"))
        self.btn_out = MDRaisedButton(text="ВИЇЗД",
                                      on_release=lambda x: self._set_direction("out"))
        seg.add_widget(self.btn_in)
        seg.add_widget(self.btn_out)
        card.add_widget(seg)

        card.add_widget(MDRaisedButton(
            text="Зчитати та керувати шлагбаумом",
            pos_hint={"center_x": .5}, on_release=self._do_pass))

        self.scan_btn = MDRaisedButton(
            text="Сканувати з веб-камери",
            md_bg_color=(0.2, 0.5, 0.3, 1),
            pos_hint={"center_x": .5}, on_release=self._scan_camera)
        card.add_widget(self.scan_btn)

        self.result_label = MDLabel(text="", halign="center", bold=True,
                                    theme_text_color="Custom", text_color=(0, 0, 0, 1))
        card.add_widget(self.result_label)

        box.add_widget(card)
        box.add_widget(MDLabel(
            text="Введіть номер вручну або скануйте з веб-камери. Якщо номер у базі "
                 "дозволених - шлагбаум відкриється, інакше доступ заборонено.",
            theme_text_color="Secondary"))
        tab.add_widget(box)

        self._set_direction("in")
        return tab

    def _set_direction(self, direction):
        self.direction = direction
        if direction == "in":
            self.btn_in.md_bg_color = ACTIVE_COLOR
            self.btn_out.md_bg_color = INACTIVE_COLOR
        else:
            self.btn_in.md_bg_color = INACTIVE_COLOR
            self.btn_out.md_bg_color = ACTIVE_COLOR

    def _do_pass(self, *a):
        text = self.plate_field.text.strip()
        if not text:
            toast("Введіть номер")
            return
        res = process_pass(text, self.direction)
        if res.allowed:
            self.result_label.text = "ШЛАГБАУМ ВІДКРИТО\n" + res.message
            self.result_label.text_color = (0.12, 0.55, 0.3, 1)
        else:
            self.result_label.text = "ШЛАГБАУМ ЗАКРИТО\n" + res.message
            self.result_label.text_color = (0.7, 0.2, 0.2, 1)
        self.plate_field.text = ""
        self.refresh_status()

    def _scan_camera(self, *a):
        import recognition
        if not recognition.camera_available():
            toast("Камера/OCR недоступні. pip install opencv-python easyocr")
            return
        self.scan_btn.text = "Сканування..."
        self.scan_btn.disabled = True
        import threading
        threading.Thread(target=self._scan_worker, daemon=True).start()

    def _scan_worker(self):
        import recognition
        from kivy.clock import Clock
        try:
            plate = recognition.scan_from_webcam(camera_index=0)
        except Exception as e:
            Clock.schedule_once(lambda dt, msg=str(e): self._scan_done(None, msg))
            return
        Clock.schedule_once(lambda dt, p=plate: self._scan_done(p, None))

    def _scan_done(self, plate, error):
        self.scan_btn.text = "Сканувати з веб-камери"
        self.scan_btn.disabled = False
        if error:
            toast("Помилка камери: " + error)
            return
        if not plate:
            self.result_label.text = "Номер не розпізнано. Спробуйте ще раз."
            self.result_label.text_color = (0.7, 0.2, 0.2, 1)
            return
        self.plate_field.text = plate
        toast("Розпізнано: " + plate)
        self._do_pass()

    def _tab_cars(self):
        tab = MDBottomNavigationItem(name="cars", text="Авто", icon="car-cog")
        box = MDBoxLayout(orientation="vertical", padding="12dp", spacing="10dp")

        form = MDCard(orientation="vertical", padding="14dp", spacing="8dp",
                      size_hint_y=None, height="320dp", elevation=2, radius=[16])
        form.add_widget(MDLabel(text="Додати авто до дозволених",
                                bold=True, size_hint_y=None, height="26dp"))
        self.f_plate = MDTextField(hint_text="Номер *")
        self.f_brand = MDTextField(hint_text="Марка")
        self.f_owner = MDTextField(hint_text="Власник")
        self.f_phone = MDTextField(hint_text="Телефон")
        for f in (self.f_plate, self.f_brand, self.f_owner, self.f_phone):
            form.add_widget(f)
        form.add_widget(MDRaisedButton(text="Додати", pos_hint={"center_x": .5},
                                       on_release=self._add_car))
        box.add_widget(form)

        scroll = MDScrollView()
        self.cars_list = MDList()
        scroll.add_widget(self.cars_list)
        box.add_widget(scroll)
        tab.add_widget(box)
        tab.bind(on_tab_press=lambda *a: self.refresh_cars())
        return tab

    def _add_car(self, *a):
        plate = self.f_plate.text.strip()
        if not plate:
            toast("Номер обов'язковий")
            return
        try:
            db.add_car(plate, self.f_brand.text.strip(),
                       self.f_owner.text.strip(), self.f_phone.text.strip())
            toast("Додано " + db.normalize_plate(plate))
            for f in (self.f_plate, self.f_brand, self.f_owner, self.f_phone):
                f.text = ""
            self.refresh_cars()
        except Exception as e:
            toast("Помилка: " + str(e))

    def refresh_cars(self):
        self.cars_list.clear_widgets()
        for c in db.list_cars():
            item = TwoLineAvatarIconListItem(
                text=c["plate"] + "  (" + (c["brand"] or "-") + ")",
                secondary_text=(c["owner"] or "власник невідомий") + " - " + (c["phone"] or "-"))
            item.add_widget(IconLeftWidget(icon="car"))
            del_btn = IconRightWidget(icon="delete")
            del_btn.bind(on_release=lambda x, cid=c["car_id"]: self._delete_car(cid))
            item.add_widget(del_btn)
            self.cars_list.add_widget(item)

    def _delete_car(self, car_id):
        db.delete_car(car_id)
        toast("Авто видалено")
        self.refresh_cars()

    def _tab_logs(self):
        tab = MDBottomNavigationItem(name="logs", text="Журнал", icon="history")
        box = MDBoxLayout(orientation="vertical", padding="8dp", spacing="6dp")

        self.clear_btn = MDRaisedButton(
            text="Очистити журнал",
            md_bg_color=(0.70, 0.20, 0.20, 1),
            pos_hint={"center_x": .5}, on_release=self._clear_logs)
        box.add_widget(self.clear_btn)

        scroll = MDScrollView()
        self.logs_list = MDList()
        scroll.add_widget(self.logs_list)
        box.add_widget(scroll)
        tab.add_widget(box)
        tab.bind(on_tab_press=lambda *a: self.refresh_logs())
        return tab

    def _clear_logs(self, *a):
        db.clear_logs()
        db.reset_occupancy()
        self.refresh_logs()
        self.refresh_status()
        toast("Журнал очищено, місця обнулено")

    def refresh_logs(self):
        self.logs_list.clear_widgets()
        for l in db.list_logs(80):
            arrow = "В'ЇЗД" if l["direction"] == "in" else "ВИЇЗД"
            ok = "Дозволено" if l["allowed"] else "Відмова"
            icon = ("login" if l["direction"] == "in" else "logout") if l["allowed"] else "cancel"
            item = TwoLineAvatarIconListItem(
                text=l["plate_read"] + " - " + arrow + " - " + ok,
                secondary_text=l["ts"] + " - " + (l["owner"] or "-"))
            item.add_widget(IconLeftWidget(icon=icon))
            self.logs_list.add_widget(item)

    def on_start(self):
        self.refresh_status()
        self.refresh_cars()
        self.refresh_logs()


if __name__ == "__main__":
    ParkingApp().run()
