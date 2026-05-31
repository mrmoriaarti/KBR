import re

PLATE_PATTERN = re.compile(r"[A-Z]{2}\d{4}[A-Z]{2}")
OCR_FIXES = {"O": "0", "I": "1", "Q": "0", "Z": "2"}
_reader = None


def clean_plate(text):
    return "".join(ch for ch in text.upper() if ch.isalnum())


def recognize(source, is_image=False):
    return clean_plate(source)


def camera_available():
    try:
        import cv2
        import easyocr
        return True
    except Exception:
        return False


def _get_reader():
    global _reader
    if _reader is None:
        import easyocr
        _reader = easyocr.Reader(["en"], gpu=False)
    return _reader


def _extract_plate(text_fragments):
    joined = clean_plate("".join(text_fragments))
    m = PLATE_PATTERN.search(joined)
    if m:
        return m.group(0)
    fixed = "".join(OCR_FIXES.get(ch, ch) for ch in joined)
    m = PLATE_PATTERN.search(fixed)
    if m:
        return m.group(0)
    candidates = [clean_plate(t) for t in text_fragments if len(clean_plate(t)) >= 6]
    return max(candidates, key=len) if candidates else ""


def _frame_variants(gray):
    import cv2
    return [
        gray,
        cv2.flip(gray, 1),
        cv2.rotate(gray, cv2.ROTATE_180),
        cv2.flip(gray, 0),
    ]


def _read_fragments(gray):
    reader = _get_reader()
    results = reader.readtext(gray)
    return [r[1] for r in results]


def recognize_from_frame(frame):
    import cv2
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.bilateralFilter(gray, 11, 17, 17)
    best = ""
    for variant in _frame_variants(gray):
        plate = _extract_plate(_read_fragments(variant))
        if PLATE_PATTERN.fullmatch(plate):
            return plate
        if len(plate) > len(best):
            best = plate
    return best


def scan_from_webcam(camera_index=0, attempts=25):
    if not camera_available():
        raise RuntimeError(
            "Камера/OCR недоступні. Встановіть: pip install opencv-python easyocr")
    import cv2
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError("Не вдалося відкрити веб-камеру (індекс %d)." % camera_index)
    try:
        plate = ""
        for _ in range(attempts):
            ok, frame = cap.read()
            if not ok:
                continue
            plate = recognize_from_frame(frame)
            if PLATE_PATTERN.fullmatch(plate):
                break
        return plate
    finally:
        cap.release()
