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


def encode(instruction):
    """Упаковать поля A и B в 3 или 5 байт в порядке little-endian."""
    opcode, operand = instruction["A"], instruction["B"]
    if type(opcode) is not int or opcode not in LAYOUTS:
        raise ValueError(f"Неизвестный код операции: {opcode!r}")
    width, size = LAYOUTS[opcode]
    if type(operand) is not int or not 0 <= operand < (1 << width):
        raise ValueError("Поле B выходит за допустимые границы")
    word = opcode | (operand << OPCODE_BITS)
    return word.to_bytes(size, BYTE_ORDER)


def format_bytes(chunk):
    """Представить машинный код в формате тестов методички."""
    return ", ".join(f"0x{byte:02X}" for byte in chunk)


def assemble(source, output, test=False, fields=False):
    """Прочитать JSON, собрать бинарный файл и вывести статистику."""
    source_text = Path(source).read_text(encoding="utf-8-sig")
    program = parse_program(json.loads(source_text))
    chunks = [encode(instruction) for instruction in program]
    data = b"".join(chunks)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    print(f"Размер двоичного файла: {len(data)} байт")
    if fields:
        for instruction in program:
            print(f"A={instruction['A']}, B={instruction['B']}")
    if test:
        for chunk in chunks:
            print(format_bytes(chunk))
    return data


def main(argv=None):
    """Обработать аргументы CLI и сообщить об ошибках без traceback."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ: вариант 8")
    parser.add_argument("source", help="Исходный JSON-файл")
    parser.add_argument("output", help="Выходной бинарный файл")
    parser.add_argument("-t", "--test", action="store_true",
                        help="Вывести байты каждой команды (этап 2)")
    parser.add_argument("--fields", action="store_true",
                        help="Вывести поля A и B (этап 1)")
    args = parser.parse_args(argv)
    try:
        assemble(args.source, args.output, args.test, args.fields)
    except (OSError, ValueError) as error:
        parser.exit(EXIT_ERROR, f"Ошибка: {error}\n")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
