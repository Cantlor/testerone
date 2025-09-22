from PyQt5.QtWidgets import QWidget, QHBoxLayout,  QVBoxLayout, QLabel, QLineEdit, QGridLayout

def create_snmp_tab(self):
    snmp_tab = QWidget()
    layout = QHBoxLayout()
    layout_snmp = QVBoxLayout()
    

    # Параметры SNMP
    self.snmp_period_normal = QLineEdit()
    self.snmp_period_fire = QLineEdit()
    self.snmp_period_break = QLineEdit()
    
    #layout_snmp.addWidget(QLabel("Период отправки сообщений"))
    # Добавляем поля в layout с метками
    #temp_layount = QHBoxLayout()

    layout_norm = QHBoxLayout()
    layout_break = QHBoxLayout()
    layout_fire = QHBoxLayout()

    temp_ico = QLabel("✅")
    temp_ico.setObjectName("ico")
    temp_name = QLabel("Нормальное\n  состояние\n    Cек")
    
    container_state = QWidget()
    layout_state = QHBoxLayout(container_state)
    container_state.setObjectName("states")

    layout_state.addWidget(temp_ico)
    layout_state.addWidget(temp_name)
    layout_norm.addWidget(container_state)
    layout_norm.addWidget(self.snmp_period_normal)
    #layout_snmp.addLayout(temp_layount)

    temp_ico = QLabel("🔥")
    temp_ico.setObjectName("ico")
    temp_name = QLabel("Пожар\n    Cек")

    container_state = QWidget()
    layout_state = QHBoxLayout(container_state)
    container_state.setObjectName("states")

    layout_state.addWidget(temp_ico)
    layout_state.addWidget(temp_name)
    layout_fire.addWidget(container_state)
    layout_fire.addWidget(self.snmp_period_fire)

    temp_ico = QLabel("🛠")
    temp_ico.setObjectName("ico")
    temp_name = QLabel("Поломка\n    Cек")

    container_state = QWidget()
    layout_state = QHBoxLayout(container_state)
    container_state.setObjectName("states")

    layout_state.addWidget(temp_ico)
    layout_state.addWidget(temp_name)
    layout_break.addWidget(container_state)
    layout_break.addWidget(self.snmp_period_break)
    
    layout_snmp.addLayout(layout_norm)
    layout_snmp.addLayout(layout_break)
    layout_snmp.addLayout(layout_fire)
    


    layout.addLayout(layout_snmp)
    #layout.addLayout(layout_ip)
    
    snmp_tab.setLayout(layout)
    snmp_tab.setStyleSheet("""
                           #ico {
                                font-size: 50px;
                           } 
                           #states {
                                min-width: 250px
                           }
                           """)
    return snmp_tab


def create_wifi_tab(self):
    wifi_tab = QWidget()
    layout = QVBoxLayout()

    # ======= Wi-Fi =======
    self.wifi_apn_name = QLineEdit()
    self.wifi_apn_pass = QLineEdit()

    layout_apn_name = QHBoxLayout()
    layout_apn_pass = QHBoxLayout()

    # контейнер для метки (чтобы ширина была одинаковой)
    container_name = QWidget()
    layout_name = QHBoxLayout(container_name)
    container_name.setObjectName("states")
    layout_name.addWidget(QLabel("Название\nWi-Fi"))
    layout_apn_name.addWidget(container_name)
    layout_apn_name.addWidget(self.wifi_apn_name)

    container_pass = QWidget()
    layout_pass = QHBoxLayout(container_pass)
    container_pass.setObjectName("states")
    layout_pass.addWidget(QLabel("Пароль\nWi-Fi"))
    layout_apn_pass.addWidget(container_pass)
    layout_apn_pass.addWidget(self.wifi_apn_pass)

  
    # ======= IP =======
    self.ip_addr1 = QLineEdit()
    self.ip_port1 = QLineEdit()

    layout_ip_addr = QHBoxLayout()
    layout_ip_port = QHBoxLayout()

    container_ip = QWidget()
    layout_ip_lbl = QHBoxLayout(container_ip)
    container_ip.setObjectName("states")
    layout_ip_lbl.addWidget(QLabel("IP адрес\nсервера"))
    layout_ip_addr.addWidget(container_ip)
    layout_ip_addr.addWidget(self.ip_addr1)

    container_port = QWidget()
    layout_port_lbl = QHBoxLayout(container_port)
    container_port.setObjectName("states")
    layout_port_lbl.addWidget(QLabel("Порт\nсервера"))
    layout_ip_port.addWidget(container_port)
    layout_ip_port.addWidget(self.ip_port1)

    # ======= собираем =======
    layout.addLayout(layout_apn_name)
    layout.addLayout(layout_apn_pass)
    layout.addLayout(layout_ip_addr)
    layout.addLayout(layout_ip_port)

    wifi_tab.setLayout(layout)
    wifi_tab.setStyleSheet("""
        #states {
            min-width: 250px;
        }
    """)

    return wifi_tab