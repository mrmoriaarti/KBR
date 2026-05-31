[app]

# Назва застосунку
title = Kontrol Parkinhu

# Ім'я пакета та домен (формують applicationId: org.diploma.parking)
package.name = parking
package.domain = org.diploma

# Тека з вихідним кодом (поточна)
source.dir = .

# Які типи файлів включати у збірку
source.include_exts = py,png,jpg,kv,atlas,ttf

# Версія застосунку
version = 1.0

# Залежності Python. KivyMD тягне kivy; sqlite3 вбудований у Python.
requirements = python3,kivy==2.3.0,kivymd==1.2.0,pillow,materialyoucolor,exceptiongroup,asyncgui,asynckivy

# Орієнтація екрана
orientation = portrait

# Повноекранний режим вимкнено (показувати статус-бар)
fullscreen = 0

# Іконка/заставка (за бажанням розкоментуйте та додайте файли)
# icon.filename = %(source.dir)s/icon.png
# presplash.filename = %(source.dir)s/presplash.png

[android]

# Версії API Android
android.api = 33
android.minapi = 24
android.ndk_api = 24

# Архітектури процесорів
android.archs = arm64-v8a, armeabi-v7a

# Дозволи (для майбутнього розширення камерою)
android.permissions = INTERNET

# Приймати ліцензії SDK автоматично
android.accept_sdk_license = True

[buildozer]

# Рівень логування (2 = докладно)
log_level = 2
warn_on_root = 1
