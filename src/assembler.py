"""Ассемблер УВМ, вариант 8: JSON -> машинный код."""

import argparse
import json
from pathlib import Path

OPCODE_BITS = 7
BYTE_ORDER = "little"
CONSTANT_BITS = 11
ADDRESS_BITS = 31
LOAD_SIZE = 3
MEMORY_SIZE = 5
EXIT_OK = 0
EXIT_ERROR = 1

COMMANDS = {
    "load": (84, "value", CONSTANT_BITS, LOAD_SIZE),
    "read": (41, "address", ADDRESS_BITS, MEMORY_SIZE),
    "write": (74, "address", ADDRESS_BITS, MEMORY_SIZE),
    "popcnt": (101, "address", ADDRESS_BITS, MEMORY_SIZE),
}
LAYOUTS = {spec[0]: spec[2:] for spec in COMMANDS.values()}


def parse_command(command):
    """Преобразовать JSON-объект в пару полей A и B."""
    if not isinstance(command, dict):
        raise ValueError("Команда должна быть JSON-объектом")
    op = command.get("op")
    if not isinstance(op, str) or op not in COMMANDS:
        raise ValueError(f"Неизвестная команда: {op!r}")
    opcode, operand, width, _ = COMMANDS[op]
    if set(command) != {"op", operand}:
        raise ValueError(f"Команда {op}: ожидаются поля op и {operand}")
    value = command[operand]
    if type(value) is not int or not 0 <= value < (1 << width):
        raise ValueError(f"{operand}: ожидается целое 0..{(1 << width)-1}")
    return {"A": opcode, "B": value}


def parse_program(source):
    """Разобрать JSON-массив команд, указав номер ошибочной команды."""
    if not isinstance(source, list):
        raise ValueError("Программа должна быть JSON-массивом")
    program = []
    for number, command in enumerate(source, start=1):
        try:
            program.append(parse_command(command))
        except ValueError as error:
            raise ValueError(f"Команда {number}: {error}") from error
    return program


def main(argv=None):
    """Вывести промежуточное представление исходной программы."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ: этап 1")
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("-t", "--test", action="store_true")
    args = parser.parse_args(argv)
    try:
        source = Path(args.source).read_text(encoding="utf-8-sig")
        program = parse_program(json.loads(source))
    except (OSError, ValueError) as error:
        parser.exit(EXIT_ERROR, f"Ошибка: {error}\n")
    if args.test:
        for instruction in program:
            print(f"A={instruction['A']}, B={instruction['B']}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
