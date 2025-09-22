# modbus_io.py
import logging
import inspect
from PyQt5.QtWidgets import QMessageBox

# --- Клиент Modbus (совместимость по версиям pymodbus) ---
try:
    # pymodbus ≥ 3.x
    from pymodbus.client import ModbusSerialClient
except Exception:  # pymodbus 1.x–2.x
    from pymodbus.client.sync import ModbusSerialClient  # type: ignore

# --- Исключения Modbus (с запасным вариантом) ---
try:
    from pymodbus.exceptions import ModbusException, ModbusIOException
except Exception:
    ModbusException = Exception
    ModbusIOException = Exception

# --------------------------------------------------------------------------------------
# ВСПОМОГАТЕЛЬНОЕ: определить, какой ключ параметра использует текущий клиент: 'slave' или 'unit'
# --------------------------------------------------------------------------------------
def _unit_kw_for(client) -> str | None:
    """
    Возвращает 'slave' или 'unit' (в зависимости от версии pymodbus),
    либо None если сигнатура нестандартная.
    """
    try:
        sig = inspect.signature(client.read_holding_registers)
        params = sig.parameters
        if "slave" in params:
            return "slave"   # это твой случай (ошибка была на 'unit')
        if "unit" in params:
            return "unit"
    except Exception:
        pass
    return None

# --------------------------------------------------------------------------------------
# УТИЛИТА: безопасный QMessageBox (если self не QWidget)
# --------------------------------------------------------------------------------------
def _msg_critical(parent, title: str, text: str) -> None:
    try:
        QMessageBox.critical(parent if parent else None, title, text)
    except Exception:
        # если нет GUI-контекста — просто залогируем
        logging.error("%s: %s", title, text)

# --------------------------------------------------------------------------------------
# ЧТЕНИЕ РЕГИСТРОВ
# --------------------------------------------------------------------------------------
def read_register(self, address: int, count: int, unit_id: int):
    """
    Возвращает список регистров (list[int]) или None при ошибке.
    Требуется, чтобы у self был .client = ModbusSerialClient.
    """
    try:
        if not hasattr(self, "client") or self.client is None:
            _msg_critical(self, "Ошибка", "Modbus клиент не инициализирован")
            logging.error("Modbus client is not initialized")
            return None

        unit_kw = getattr(self, "_unit_kw", None)
        if unit_kw is None:
            unit_kw = _unit_kw_for(self.client)
            setattr(self, "_unit_kw", unit_kw)

        kwargs = {unit_kw: unit_id} if unit_kw else {}

        # В некоторых версиях возвращается объект с .isError() и .registers,
        # в старых может возвращаться bool/None — обработаем оба случая.
        result = self.client.read_holding_registers(address=address, count=count, **kwargs)

        # есть метод isError() -> проверяем
        if hasattr(result, "isError") and callable(getattr(result, "isError")):
            if result.isError():  # type: ignore
                logging.error("Ошибка чтения регистра %s: %s", address, result)
                _msg_critical(self, "Ошибка Modbus", str(result))
                return None
            return getattr(result, "registers", None)

        # нет isError(): считаем, что это удачный ответ с .registers
        return getattr(result, "registers", None)

    except (ModbusIOException, ModbusException) as e:
        _msg_critical(self, "Ошибка Modbus", str(e))
        logging.error("ModbusException: %s", e)
        return None
    except Exception as e:
        _msg_critical(self, "Ошибка", str(e))
        logging.error("Exception: %s", e)
        return None

# --------------------------------------------------------------------------------------
# ЗАПИСЬ РЕГИСТРОВ
# --------------------------------------------------------------------------------------
def write_register(self, address: int, values, unit_id: int) -> bool:
    """
    Записывает регистры. values: int или Iterable[int].
    Возвращает True/False.
    Требуется, чтобы у self был .client = ModbusSerialClient.
    """
    try:
        if not hasattr(self, "client") or self.client is None:
            _msg_critical(self, "Ошибка", "Modbus клиент не инициализирован")
            logging.error("Modbus client is not initialized")
            return False

        unit_kw = getattr(self, "_unit_kw", None)
        if unit_kw is None:
            unit_kw = _unit_kw_for(self.client)
            setattr(self, "_unit_kw", unit_kw)

        kwargs = {unit_kw: unit_id} if unit_kw else {}

        # Если значение одно число — используем write_register, иначе write_registers
        if isinstance(values, int):
            result = self.client.write_register(address=address, value=values, **kwargs)
        else:
            result = self.client.write_registers(address=address, values=list(values), **kwargs)

        if hasattr(result, "isError") and callable(getattr(result, "isError")):
            if result.isError():  # type: ignore
                logging.error("Ошибка записи регистра %s: %s", address, result)
                _msg_critical(self, "Ошибка Modbus", str(result))
                return False

        return True

    except (ModbusIOException, ModbusException) as e:
        _msg_critical(self, "Ошибка Modbus", str(e))
        logging.error("ModbusException: %s", e)
        return False
    except Exception as e:
        _msg_critical(self, "Ошибка", str(e))
        logging.error("Exception: %s", e)
        return False
