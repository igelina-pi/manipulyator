import sys,random
from datetime import datetime
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *

class ArmPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ARM165")
        self.resize(780,580)
        a=QWidget();self.setCentralWidget(a);lay=QVBoxLayout(a)
        self.c=QLabel("TCP: ---");self.c.setStyleSheet("font-size:15px;padding:8px;")
        lay.addWidget(self.c)
        self.f=QTextEdit();self.f.setMaximumHeight(240);self.f.setReadOnly(True)
        lay.addWidget(self.f)
        r=QHBoxLayout()
        self.m1=QPushButton("Cart");self.m2=QPushButton("Joint")
        self.a1=QPushButton("Actuator");self.p=QPushButton("Pause")
        self.s=QPushButton("Stop")
        r.addWidget(self.m1);r.addWidget(self.m2);r.addWidget(self.a1)
        r.addWidget(self.p);r.addWidget(self.s)
        lay.addLayout(r)
        self.e=[]
        self.t=QTimer();self.t.timeout.connect(self.u);self.t.start(350)
        self.m1.clicked.connect(lambda:self.l("Cart"))
        self.m2.clicked.connect(lambda:self.l("Joint"))
        self.a1.clicked.connect(lambda:self.l("Actuator"))
        self.p.clicked.connect(lambda:self.l("Pause"))
        self.s.clicked.connect(lambda:self.l("Stop"))
        self.statusBar().showMessage("192.168.1.10")
    
    def u(self):
        d=[round(random.uniform(-0.3,0.75),3)for _ in range(6)]
        self.c.setText(f"TCP: X:{d[0]:.3f} Y:{d[1]:.3f} Z:{d[2]:.3f} RX:{d[3]:.3f} RY:{d[4]:.3f} RZ:{d[5]:.3f}")
        self.l("TCP update")
    
    def l(self,m):
        self.e.append(f"[{datetime.now().strftime('%H:%M:%S')}] {m}")
        self.f.setPlainText("\n".join(self.e[-22:]))

app=QApplication(sys.argv)
p=ArmPanel()
p.show()
sys.exit(app.exec_())
