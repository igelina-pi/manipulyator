import sys, random  # sys - для запуска Qt приложения, random - для генерации случайных чисел
from datetime import datetime  # для времени в логах
from PyQt5.QtWidgets import *  # все виджеты Qt (кнопки, лейблы, окна и т.д.)
from PyQt5.QtCore import *  # таймеры, сигналы Qt


class ArmPanel(QMainWindow):  # главное окно приложения (наследник QMainWindow)
    def __init__(self):  # конструктор - создаёт интерфейс
        super().__init__()  # вызываем конструктор родителя
        self.setWindowTitle("ARM165")  # заголовок окна
        self.resize(780, 580)  # размер окна 780x580 пикселей

        # Центральный виджет (контейнер для всего содержимого)
        a = QWidget()  # создаём пустой QWidget
        self.setCentralWidget(a)  # делаем его главным контейнером

        # Вертикальный layout (расположение элементов сверху вниз)
        lay = QVBoxLayout(a)  # привязываем layout к виджету a

        # Статус TCP координат робота
        self.c = QLabel("TCP: ---")  # лейбл для показа координат
        self.c.setStyleSheet("font-size:15px;padding:8px;")  # стиль: шрифт 15px, отступы
        lay.addWidget(self.c)  # добавляем в layout

        # Лог команд (текстовое поле только для чтения)
        self.f = QTextEdit()  # многострочное текстовое поле
        self.f.setMaximumHeight(240)  # максимальная высота 240px
        self.f.setReadOnly(True)  # только чтение (нельзя редактировать)
        lay.addWidget(self.f)  # добавляем в layout

        # Горизонтальная панель кнопок
        r = QHBoxLayout()  # горизонтальный layout

        # Создаём кнопки управления роботом
        self.m1 = QPushButton("Cart")  # Cartesian (декартовы координаты)
        self.m2 = QPushButton("Joint")  # Joint (углы суставов)
        self.a1 = QPushButton("Actuator")  # актуаторы (дополнительное управление)
        self.p = QPushButton("Pause")  # пауза
        self.s = QPushButton("Stop")  # стоп

        # Добавляем кнопки в горизонтальный layout
        r.addWidget(self.m1)
        r.addWidget(self.m2)
        r.addWidget(self.a1)
        r.addWidget(self.p)
        r.addWidget(self.s)
        lay.addLayout(r)  # добавляем панель кнопок в главный layout

        # Список логов команд
        self.e = []  # пустой список для хранения последних 22 команд

        # Таймер для обновления координат
        self.t = QTimer()  # создаём таймер
        self.t.timeout.connect(self.u)  # при срабатывании вызываем метод u()
        self.t.start(350)  # запускаем каждые 350мс (~3 раза в секунду)

        # Подключаем кнопки к обработчикам нажатий
        self.m1.clicked.connect(lambda: self.l("Cart"))  # lambda - передаёт параметр
        self.m2.clicked.connect(lambda: self.l("Joint"))
        self.a1.clicked.connect(lambda: self.l("Actuator"))
        self.p.clicked.connect(lambda: self.l("Pause"))
        self.s.clicked.connect(lambda: self.l("Stop"))

        # Нижняя статусная строка
        self.statusBar().showMessage("192.168.1.10")  # IP робота

    def u(self):  # update - обновляет координаты TCP (таймер)
        # Генерируем 6 случайных координат робота: X,Y,Z,RX,RY,RZ
        d = [round(random.uniform(-0.3, 0.75), 3) for _ in range(6)]
        # Форматируем строку: TCP: X:0.123 Y:0.456 ... (3 знака после запятой)
        self.c.setText(f"TCP: X:{d[0]:.3f} Y:{d[1]:.3f} Z:{d[2]:.3f} RX:{d[3]:.3f} RY:{d[4]:.3f} RZ:{d[5]:.3f}")
        self.l("TCP update")  # добавляем в лог

    def l(self, m):  # log - добавляет команду в лог
        # Добавляем в список: [HH:MM:SS] Command
        self.e.append(f"[{datetime.now().strftime('%H:%M:%S')}] {m}")
        # Показываем только последние 22 строки (экономим память)
        self.f.setPlainText("\n".join(self.e[-22:]))


# Запуск приложения
app = QApplication(sys.argv)  # создаём Qt приложение
p = ArmPanel()  # создаём главное окно
p.show()  # показываем окно
sys.exit(app.exec_())  # запускаем главный цикл Qt
