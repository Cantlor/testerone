from defaults import DEFAULTS
from converters import string_to_registers, ip_to_registers

def write_snmp_parameters(self, unit_id, parameters):
    self.write_register(16, [parameters.get('SNMP_PERIOD_NORMAL', DEFAULTS["SNMP_PERIOD_NORMAL"])], unit_id)
    self.write_register(17, [parameters.get('SNMP_PERIOD_FIRE',   DEFAULTS["SNMP_PERIOD_FIRE"])], unit_id)
    self.write_register(18, [parameters.get('SNMP_PERIOD_BREAK',  DEFAULTS["SNMP_PERIOD_BREAK"])], unit_id)

    ip_addr1 = parameters.get('IP_ADDR1', '').strip()
    ip_addr1_regs = ip_to_registers(ip_addr1)  # здесь пусть бросит исключение, если IP пустой/невалидный
    self.write_register(19, ip_addr1_regs, unit_id)

    self.write_register(21, [parameters.get('IP_PORT1', DEFAULTS["IP_PORT1"])], unit_id)

def write_wifi_parameters(self, unit_id, parameters):
    wifi_name = parameters.get('WIFI_APN_NAME', "")
    wifi_pass = parameters.get('WIFI_APN_PASS', "")
    self.write_register(33, string_to_registers(wifi_name, 32), unit_id)
    self.write_register(49, string_to_registers(wifi_pass, 32), unit_id)
