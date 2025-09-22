from converters import (
    registers_to_string, registers_to_fixed_string,
    registers_to_ip, registers_to_mac
)

def read_snmp_parameters(self, unit_id):
    # SNMP_PERIOD_NORMAL (регистр 16)
    snmp_period_normal = self.read_register(16, 1, unit_id)
    if snmp_period_normal:
        self.snmp_period_normal.setText(str(snmp_period_normal[0]))

    # SNMP_PERIOD_FIRE (регистр 17)
    snmp_period_fire = self.read_register(17, 1, unit_id)
    if snmp_period_fire:
        self.snmp_period_fire.setText(str(snmp_period_fire[0]))

    # SNMP_PERIOD_BREAK (регистр 18)
    snmp_period_break = self.read_register(18, 1, unit_id)
    if snmp_period_break:
        self.snmp_period_break.setText(str(snmp_period_break[0]))

    # IP_ADDR1 (регистр 19, 2 регистра)
    ip_addr1_regs = self.read_register(19, 2, unit_id)
    if ip_addr1_regs:
        ip_addr1 = registers_to_ip(ip_addr1_regs)
        self.ip_addr1.setText(ip_addr1)

    # IP_PORT1 (регистр 21)
    ip_port1 = self.read_register(21, 1, unit_id)
    if ip_port1:
        self.ip_port1.setText(str(ip_port1[0]))

def read_wifi_parameters(self, unit_id):
    # WIFI_APN_NAME (регистр 33, 16 регистров)
    wifi_apn_name_regs = self.read_register(33, 16, unit_id)
    if wifi_apn_name_regs:
        wifi_apn_name = registers_to_string(wifi_apn_name_regs)
        self.wifi_apn_name.setText(wifi_apn_name)

    # WIFI_APN_PASS (регистр 49, 16 регистров)
    wifi_apn_pass_regs = self.read_register(49, 16, unit_id)
    if wifi_apn_pass_regs:
        wifi_apn_pass = registers_to_string(wifi_apn_pass_regs)
        self.wifi_apn_pass.setText(wifi_apn_pass)

def read_module_info(self, unit_id):
    # VERSION (регистр 129)
    version = self.read_register(129, 1, unit_id)
    if version:
        self.version_value.setText(str(version[0]))

    # MAC_ADR (регистр 130, 3 регистра)
    mac_regs = self.read_register(130, 3, unit_id)
    if mac_regs:
        mac_address = registers_to_mac(mac_regs)
        self.module_id_value.setText(mac_address)
