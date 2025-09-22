def registers_to_string(registers):
    bytes_array = b''.join([reg.to_bytes(2, byteorder='big') for reg in registers])
    string = bytes_array.split(b'\x00', 1)[0].decode('ascii', errors='ignore')
    return string

def string_to_registers(text, max_bytes):
    bytes_array = text.encode('ascii', errors='ignore') + b'\x00'
    bytes_array = bytes_array[:max_bytes]  # Ограничение по длине
    # Добавляем padding, если строка короче
    bytes_array += b'\x00' * (max_bytes - len(bytes_array))
    registers = [int.from_bytes(bytes_array[i:i + 2], byteorder='big') for i in range(0, len(bytes_array), 2)]
    return registers

def registers_to_fixed_string(registers, length):
    bytes_array = b''.join([reg.to_bytes(2, byteorder='big') for reg in registers])
    string = bytes_array[:length].decode('ascii', errors='ignore').rstrip('\x00')
    return string

def fixed_string_to_registers(text, length):
    bytes_array = text.encode('ascii', errors='ignore')
    bytes_array = bytes_array.ljust(length, b'\x00')  # Заполняем нулями до нужной длины
    registers = [int.from_bytes(bytes_array[i:i + 2], byteorder='big') for i in range(0, length, 2)]
    return registers

def registers_to_ip(registers):
    bytes_array = b''.join([reg.to_bytes(2, byteorder='big') for reg in registers])
    ip_address = '.'.join(str(b) for b in bytes_array)
    return ip_address

def ip_to_registers(ip_address):
    bytes_array = bytes(int(part) for part in ip_address.split('.'))
    # Проверяем, что IP-адрес корректный и состоит из 4 байт
    if len(bytes_array) != 4:
        raise ValueError("Некорректный IP-адрес")
    # Дополняем до 4 байт (2 регистра по 2 байта)
    registers = [int.from_bytes(bytes_array[i:i + 2], byteorder='big') for i in range(0, 4, 2)]
    return registers

def registers_to_mac(registers):
    bytes_array = b''.join([reg.to_bytes(2, byteorder='big') for reg in registers])
    mac_address = ':'.join(f'{b:02X}' for b in bytes_array)
    return mac_address
