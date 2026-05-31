import database as db
import recognition


class GateResult:
    def __init__(self, allowed, message, plate, direction, free_spots, car=None):
        self.allowed = allowed
        self.message = message
        self.plate = plate
        self.direction = direction
        self.free_spots = free_spots
        self.car = car

    @property
    def barrier(self):
        return "ВІДКРИТО" if self.allowed else "ЗАКРИТО"


def process_pass(source, direction, is_image=False):
    if direction not in ("in", "out"):
        raise ValueError("direction має бути 'in' або 'out'")

    plate = recognition.recognize(source, is_image=is_image)
    if not plate:
        db.add_log(None, "(не розпізнано)", direction, False)
        s = db.get_status()
        return GateResult(False, "Номер не розпізнано. Шлагбаум закрито.",
                          plate, direction, s["free_spots"])

    car = db.find_car_by_plate(plate)
    if car is None:
        db.add_log(None, plate, direction, False)
        s = db.get_status()
        return GateResult(False, f"Доступ заборонено. {plate} відсутній у базі.",
                          plate, direction, s["free_spots"])

    if direction == "in":
        if not db.change_free_spots(-1):
            db.add_log(car["car_id"], plate, direction, False)
            s = db.get_status()
            return GateResult(False, "Паркінг заповнений. Місць немає.",
                              plate, direction, s["free_spots"], car)
        action = "В'ЇЗД"
    else:
        db.change_free_spots(+1)
        action = "ВИЇЗД"

    db.add_log(car["car_id"], plate, direction, True)
    s = db.get_status()
    msg = f"Шлагбаум відкрито. {action}: {plate} ({car['owner'] or 'власник невідомий'})."
    return GateResult(True, msg, plate, direction, s["free_spots"], car)
