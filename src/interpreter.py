"""Интерпретатор УВМ, вариант 8: машинный код -> дамп CSV."""

import argparse
import csv
from pathlib import Path

OP_LOAD = 84
OP_READ = 41
OP_WRITE = 74
OP_POPCNT = 101
OPCODE_BITS = 7
OPCODE_MASK = (1 << OPCODE_BITS) - 1
CONSTANT_BITS = 11
ADDRESS_BITS = 31
ADDRESS_LIMIT = 1 << ADDRESS_BITS
BYTE_ORDER = "little"
LOAD_SIZE = 3
MEMORY_SIZE = 5
EXIT_OK = 0
EXIT_ERROR = 1

LAYOUTS = {
    OP_LOAD: (LOAD_SIZE, CONSTANT_BITS),
    OP_READ: (MEMORY_SIZE, ADDRESS_BITS),
    OP_WRITE: (MEMORY_SIZE, ADDRESS_BITS),
    OP_POPCNT: (MEMORY_SIZE, ADDRESS_BITS),
}


def decode(code, pc):
    """Декодировать одну команду и вернуть поля и следующий адрес PC."""
    if not 0 <= pc < len(code):
        raise ValueError(f"PC вне памяти команд: {pc}")
    opcode = code[pc] & OPCODE_MASK
    if opcode not in LAYOUTS:
        raise ValueError(f"PC={pc}: неизвестный код операции {opcode}")
    size, width = LAYOUTS[opcode]
    next_pc = pc + size
    if next_pc > len(code):
        raise ValueError(f"PC={pc}: неполная команда")
    word = int.from_bytes(code[pc:next_pc], BYTE_ORDER)
    if word >> (OPCODE_BITS + width):
        raise ValueError(f"PC={pc}: ненулевые резервные биты")
    operand = (word >> OPCODE_BITS) & ((1 << width) - 1)
    return {"A": opcode, "B": operand}, next_pc


class Machine:
    """УВМ с аккумулятором и раздельной памятью команд и данных."""

    def __init__(self, code):
        """Создать машину с нулевым аккумулятором и пустой памятью."""
        self.code = bytes(code)
        self.memory = {}
        self.accumulator = 0
        self.pc = 0
        self.executed = 0
        self.handlers = {
            OP_LOAD: self.load,
            OP_READ: self.read,
            OP_WRITE: self.write,
            OP_POPCNT: self.popcnt,
        }

    def load(self, value):
        """Загрузить константу в аккумулятор."""
        self.accumulator = value

    def read(self, address):
        """Загрузить значение ячейки; незаписанные ячейки равны нулю."""
        self.accumulator = self.memory.get(address, 0)

    def write(self, address):
        """Записать аккумулятор по адресу B."""
        self.memory[address] = self.accumulator

    def popcnt(self, address):
        """Записать число единичных битов, не меняя аккумулятор."""
        self.memory[address] = bin(self.accumulator).count("1")

    def execute(self, instruction):
        """Выполнить команду из промежуточного представления."""
        self.handlers[instruction["A"]](instruction["B"])

    def run(self):
        """Выполнить все команды до конца бинарного файла."""
        while self.pc < len(self.code):
            instruction, next_pc = decode(self.code, self.pc)
            self.execute(instruction)
            self.pc = next_pc
            self.executed += 1


def parse_range(text):
    """Проверить полуоткрытый диапазон START:END."""
    try:
        start, end = map(int, text.split(":"))
    except ValueError as error:
        raise ValueError("Ожидается диапазон START:END") from error
    if not 0 <= start < end <= ADDRESS_LIMIT:
        raise ValueError(f"Требуется 0 <= START < END <= {ADDRESS_LIMIT}")
    return start, end


def write_dump(path, memory, start, end):
    """Записать все ячейки заданного диапазона в CSV (END исключён)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("address", "value"))
        writer.writerows((i, memory.get(i, 0)) for i in range(start, end))


def interpret(binary, dump, addr_range):
    """Выполнить бинарную программу и сохранить указанный дамп."""
    start, end = parse_range(addr_range)
    machine = Machine(Path(binary).read_bytes())
    machine.run()
    write_dump(dump, machine.memory, start, end)
    print(f"Выполнено команд: {machine.executed}")
    print(f"Дамп памяти [{start}:{end}) сохранён: {dump}")
    return machine


def main(argv=None):
    """Обработать аргументы CLI и сообщить об ошибках без traceback."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ: 8")
    parser.add_argument("binary", help="Бинарный файл программы")
    parser.add_argument("dump", help="Выходной CSV-файл")
    parser.add_argument("-r", "--range", required=True, metavar="START:END",
                        help="Диапазон адресов, END не включается")
    args = parser.parse_args(argv)
    try:
        interpret(args.binary, args.dump, args.range)
    except (OSError, ValueError) as error:
        parser.exit(EXIT_ERROR, f"Ошибка: {error}\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
