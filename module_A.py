import sys, random
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *


class SettingsDialog(QDialog):
    def __init__(self, parent=None, current_speed=50, current_interval=350):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setModal(True)

        self.speed_spin = QSpinBox()
        self.speed_spin.setRange(1, 100)
        self.speed_spin.setValue(current_speed)

        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(50, 2000)   # мс
        self.interval_spin.setValue(current_interval)

        form = QFormLayout()
        form.addRow("Speed (%)", self.speed_spin)
        form.addRow("TCP update interval (ms)", self.interval_spin)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addLayout(form)
        lay.addWidget(btn_box)

    def get_values(self):
        return self.speed_spin.value(), self.interval_spin.value()


class ArmPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ARM165")
        self.resize(900, 650)

        self.connected = False
        self.auto_running = False
        self.auto_index = 0
        self.tcp_interval = 350      # интервал обновления таймера, мс
        self.current_speed = 50      # логическая скорость (%)

        self.auto_steps = [
            {"x": 0.1, "y": 0.2, "z": 0.3, "rx": 0.0, "ry": 0.0, "rz": 0.0},
            {"x": 0.2, "y": 0.1, "z": 0.4, "rx": 0.1, "ry": 0.0, "rz": 0.0},
            {"x": 0.0, "y": 0.0, "z": 0.2, "rx": 0.0, "ry": 0.0, "rz": 0.0},
        ]

        a = QWidget()
        self.setCentralWidget(a)
        main_lay = QVBoxLayout(a)

        # Верхняя панель состояния
        top = QHBoxLayout()
        self.c = QLabel("TCP: ---")
        self.c.setStyleSheet("font-size:15px;padding:8px;")
        top.addWidget(self.c)

        self.state = QLabel("State: DISCONNECTED")
        self.speed = QLabel(f"Speed: {self.current_speed}%")
        self.grip_state = QLabel("Gripper: UNKNOWN")
        top.addWidget(self.state)
        top.addWidget(self.speed)
        top.addWidget(self.grip_state)

        main_lay.addLayout(top)

        # Видеопотоки (заглушки)
        cams = QHBoxLayout()
        self.cam1 = QLabel("Camera 1 (stub)")
        self.cam1.setFixedSize(320, 240)
        self.cam1.setStyleSheet("background:#222;color:#ccc;border:1px solid #555;")
        self.cam1.setAlignment(Qt.AlignCenter)

        self.cam2 = QLabel("Camera 2 (stub)")
        self.cam2.setFixedSize(320, 240)
        self.cam2.setStyleSheet("background:#222;color:#ccc;border:1px solid #555;")
        self.cam2.setAlignment(Qt.AlignCenter)

        cams.addWidget(self.cam1)
        cams.addWidget(self.cam2)
        main_lay.addLayout(cams)

        # Лог системы
        self.f = QTextEdit()
        self.f.setMaximumHeight(200)
        self.f.setReadOnly(True)
        main_lay.addWidget(self.f)
        self.e = []

        # Панель подключения, режимов и настроек
        conn_lay = QHBoxLayout()
        self.conn_btn = QPushButton("Connect")
        self.disc_btn = QPushButton("Disconnect")
        self.auto_start = QPushButton("Start Auto")
        self.auto_pause = QPushButton("Pause Auto")
        self.auto_stop = QPushButton("Stop Auto")
        self.settings_btn = QPushButton("Settings")   # ← новая кнопка
        self.help_btn = QPushButton("Help")

        conn_lay.addWidget(self.conn_btn)
        conn_lay.addWidget(self.disc_btn)
        conn_lay.addWidget(self.auto_start)
        conn_lay.addWidget(self.auto_pause)
        conn_lay.addWidget(self.auto_stop)
        conn_lay.addWidget(self.settings_btn)
        conn_lay.addWidget(self.help_btn)
        main_lay.addLayout(conn_lay)

        # Ввод координат TCP
        coord_lay = QGridLayout()
        coord_lay.addWidget(QLabel("X"), 0, 0)
        coord_lay.addWidget(QLabel("Y"), 0, 1)
        coord_lay.addWidget(QLabel("Z"), 0, 2)
        coord_lay.addWidget(QLabel("RX"), 0, 3)
        coord_lay.addWidget(QLabel("RY"), 0, 4)
        coord_lay.addWidget(QLabel("RZ"), 0, 5)

        self.x_edit = QLineEdit("0.0")
        self.y_edit = QLineEdit("0.0")
        self.z_edit = QLineEdit("0.0")
        self.rx_edit = QLineEdit("0.0")
        self.ry_edit = QLineEdit("0.0")
        self.rz_edit = QLineEdit("0.0")

        coord_lay.addWidget(self.x_edit, 1, 0)
        coord_lay.addWidget(self.y_edit, 1, 1)
        coord_lay.addWidget(self.z_edit, 1, 2)
        coord_lay.addWidget(self.rx_edit, 1, 3)
        coord_lay.addWidget(self.ry_edit, 1, 4)
        coord_lay.addWidget(self.rz_edit, 1, 5)

        self.move_btn = QPushButton("Move TCP")
        coord_lay.addWidget(self.move_btn, 1, 6)

        main_lay.addLayout(coord_lay)

        # Ручной джог
        jog_lay = QGridLayout()
        step_label = QLabel("Jog step (m):")
        self.step_edit = QLineEdit("0.01")
        jog_lay.addWidget(step_label, 0, 0)
        jog_lay.addWidget(self.step_edit, 0, 1)

        self.jx_p = QPushButton("+X")
        self.jx_m = QPushButton("-X")
        self.jy_p = QPushButton("+Y")
        self.jy_m = QPushButton("-Y")
        self.jz_p = QPushButton("+Z")
        self.jz_m = QPushButton("-Z")

        jog_lay.addWidget(self.jx_p, 1, 0)
        jog_lay.addWidget(self.jx_m, 1, 1)
        jog_lay.addWidget(self.jy_p, 1, 2)
        jog_lay.addWidget(self.jy_m, 1, 3)
        jog_lay.addWidget(self.jz_p, 1, 4)
        jog_lay.addWidget(self.jz_m, 1, 5)

        main_lay.addLayout(jog_lay)

        # Управление гриппером и режимами
        r = QHBoxLayout()
        self.m1 = QPushButton("Cart")
        self.m2 = QPushButton("Joint")
        self.a1 = QPushButton("Actuator")
        self.p = QPushButton("Pause")
        self.s = QPushButton("Stop")
        self.grip_open = QPushButton("Gripper Open")
        self.grip_close = QPushButton("Gripper Close")

        r.addWidget(self.m1)
        r.addWidget(self.m2)
        r.addWidget(self.a1)
        r.addWidget(self.p)
        r.addWidget(self.s)
        r.addWidget(self.grip_open)
        r.addWidget(self.grip_close)
        main_lay.addLayout(r)

        # Таймеры
        self.t = QTimer()
        self.t.timeout.connect(self.u)
        self.t.start(self.tcp_interval)

        self.auto_timer = QTimer()
        self.auto_timer.timeout.connect(self.run_auto_step)

        # Сигналы
        self.m1.clicked.connect(lambda: self.l("Mode: Cart"))
        self.m2.clicked.connect(lambda: self.l("Mode: Joint"))
        self.a1.clicked.connect(lambda: self.l("Mode: Actuator"))
        self.p.clicked.connect(lambda: self.l("Pause pressed"))
        self.s.clicked.connect(lambda: self.l("Stop pressed"))

        self.conn_btn.clicked.connect(self.connect_robot)
        self.disc_btn.clicked.connect(self.disconnect_robot)
        self.move_btn.clicked.connect(self.move_tcp_safe)

        self.jx_p.clicked.connect(lambda: self.jog_axis("X", +1))
        self.jx_m.clicked.connect(lambda: self.jog_axis("X", -1))
        self.jy_p.clicked.connect(lambda: self.jog_axis("Y", +1))
        self.jy_m.clicked.connect(lambda: self.jog_axis("Y", -1))
        self.jz_p.clicked.connect(lambda: self.jog_axis("Z", +1))
        self.jz_m.clicked.connect(lambda: self.jog_axis("Z", -1))

        self.grip_open.clicked.connect(self.open_gripper)
        self.grip_close.clicked.connect(self.close_gripper)

        self.auto_start.clicked.connect(self.start_auto)
        self.auto_pause.clicked.connect(self.pause_auto)
        self.auto_stop.clicked.connect(self.stop_auto)

        self.help_btn.clicked.connect(self.show_help)
        self.settings_btn.clicked.connect(self.show_settings)   # ← кнопка настроек

        self.statusBar().showMessage("192.168.1.10")

    # Обновление TCP (эмуляция)
    def u(self):
        d = [round(random.uniform(-0.3, 0.75), 3) for _ in range(6)]
        self.c.setText(
            f"TCP: X:{d[0]:.3f} Y:{d[1]:.3f} Z:{d[2]:.3f} "
            f"RX:{d[3]:.3f} RY:{d[4]:.3f} RZ:{d[5]:.3f}"
        )
        self.l("TCP update")

    #  Лог
    def l(self, m):
        self.e.append(f"[{datetime.now().strftime('%H:%M:%S')}] {m}")
        self.f.setPlainText("\n".join(self.e[-60:]))
        self.f.verticalScrollBar().setValue(self.f.verticalScrollBar().maximum())

    # Подключение / отключение
    def connect_robot(self):
        self.connected = True
        self.state.setText("State: CONNECTED")
        self.l("Connected to robot")

    def disconnect_robot(self):
        self.connected = False
        self.state.setText("State: DISCONNECTED")
        self.l("Disconnected from robot")

    # Move TCP
    def move_tcp_safe(self):
        if not self.connected:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с роботом")
            self.l("Move TCP failed: not connected")
            return
        try:
            x = float(self.x_edit.text())
            y = float(self.y_edit.text())
            z = float(self.z_edit.text())
            rx = float(self.rx_edit.text())
            ry = float(self.ry_edit.text())
            rz = float(self.rz_edit.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка ввода", "Координаты должны быть числами")
            self.l("Move TCP failed: invalid coordinates")
            return

        self.l(f"Move TCP to X={x} Y={y} Z={z} RX={rx} RY={ry} RZ={rz}")

    # Джог
    def jog_axis(self, axis, direction):
        if not self.connected:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с роботом")
            self.l(f"Jog {axis} failed: not connected")
            return
        try:
            step = float(self.step_edit.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка ввода", "Шаг должен быть числом")
            self.l("Jog failed: invalid step")
            return

        step_val = step * direction
        self.l(f"Jog {axis} {step_val:+.3f} m")

    # Гриппер
    def open_gripper(self):
        if not self.connected:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с роботом")
            self.l("Gripper Open failed: not connected")
            return
        self.grip_state.setText("Gripper: OPEN")
        self.l("Gripper Open")

    def close_gripper(self):
        if not self.connected:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с роботом")
            self.l("Gripper Close failed: not connected")
            return
        self.grip_state.setText("Gripper: CLOSED")
        self.l("Gripper Close")

    # Автоматический режим
    def start_auto(self):
        if not self.connected:
            QMessageBox.warning(self, "Ошибка", "Нет соединения с роботом")
            self.l("Auto start failed: not connected")
            return
        if self.auto_running:
            return
        self.auto_running = True
        self.auto_index = 0
        self.l("Auto mode started")
        self.auto_timer.start(1000)

    def pause_auto(self):
        if not self.auto_running:
            return
        self.auto_timer.stop()
        self.auto_running = False
        self.l("Auto mode paused")

    def stop_auto(self):
        self.auto_timer.stop()
        self.auto_running = False
        self.auto_index = 0
        self.l("Auto mode stopped")

    def run_auto_step(self):
        if not self.auto_running:
            return
        if self.auto_index >= len(self.auto_steps):
            self.l("Auto program finished")
            self.stop_auto()
            return
        step = self.auto_steps[self.auto_index]
        self.l(
            "Auto step "
            f"{self.auto_index + 1}/{len(self.auto_steps)} -> "
            f"X={step['x']} Y={step['y']} Z={step['z']} "
            f"RX={step['rx']} RY={step['ry']} RZ={step['rz']}"
        )
        self.auto_index += 1

    # Help
    def show_help(self):
        text = (
            "ARM165 Control Panel\n\n"
            "- Connect/Disconnect: соединение с роботом.\n"
            "- Move TCP: перемещение в заданные координаты.\n"
            "- Jog: пошаговое перемещение по осям.\n"
            "- Gripper: управление захватом.\n"
            "- Auto: выполнение заранее заданной программы.\n"
            "- Settings: настройка скорости и интервала обновления."
        )
        QMessageBox.information(self, "Help", text)

    # Settings
    def show_settings(self):
        dlg = SettingsDialog(
            parent=self,
            current_speed=self.current_speed,
            current_interval=self.tcp_interval,
        )
        if dlg.exec_():
            speed, interval = dlg.get_values()
            self.current_speed = speed
            self.tcp_interval = interval
            self.speed.setText(f"Speed: {self.current_speed}%")
            self.t.start(self.tcp_interval)
            self.l(f"Settings updated: speed={speed}%, interval={interval} ms")


app = QApplication(sys.argv)
p = ArmPanel()
p.show()
sys.exit(app.exec_())
