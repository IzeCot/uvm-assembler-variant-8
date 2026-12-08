"""Проверки кодирования, выполнения и CLI варианта 8."""

import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.assembler import encode, parse_program
from src.interpreter import Machine, decode, parse_range

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
SPEC_BYTES = ["54 00 01", "29 BE 00 00 00", "4A B9 00 00 00",
              "65 88 00 00 00"]
ADDRESS_MAX = (1 << 31) - 1


def example(name):
    """Загрузить исходный пример."""
    return json.loads((EXAMPLES / f"{name}.json").read_text())


def binary(commands):
    """Собрать исходные команды в байты."""
    return b"".join(map(encode, parse_program(commands)))


def execute(name):
    """Собрать и выполнить пример."""
    machine = Machine(binary(example(name)))
    machine.run()
    return machine


class TestUVM(unittest.TestCase):
    """Тесты всех этапов разработки."""

    def test_fields(self):
        """Сравнить промежуточное представление с методичкой."""
        expected = [(84, 512), (41, 380), (74, 370), (101, 272)]
        actual = parse_program(example("spec_tests"))
        self.assertEqual([(i["A"], i["B"]) for i in actual], expected)

    def test_spec_bytes(self):
        """Сравнить каждый байт четырёх эталонных команд."""
        chunks = list(map(encode, parse_program(example("spec_tests"))))
        self.assertEqual(chunks, list(map(bytes.fromhex, SPEC_BYTES)))
        self.assertEqual(sum(map(len, chunks)), 18)

    def test_decode(self):
        """Декодировать команды разной длины без потери операндов."""
        code = b"".join(map(bytes.fromhex, SPEC_BYTES))
        pc = 0
        for expected in parse_program(example("spec_tests")):
            actual, pc = decode(code, pc)
            self.assertEqual(actual, expected)
        self.assertEqual(pc, len(code))

    def test_copy(self):
        """Проверить копирование массива и сохранение исходных данных."""
        machine = execute("copy_array")
        expected = [12, 37, 1024, 0, 2047, 42]
        for base in (100, 200):
            self.assertEqual([machine.memory[base+i] for i in range(6)],
                             expected)

    def test_alu(self):
        """POPCNT записывает результат, не меняя аккумулятор."""
        machine = execute("alu")
        self.assertEqual(machine.memory, {100: 3, 101: 13})
        self.assertEqual(machine.accumulator, 13)

    def test_vectors(self):
        """Проверить три вектора из шести элементов."""
        expected_vectors = ([0, 1, 1, 2, 3, 4], [1, 5, 3, 6, 7, 8],
                            [1, 10, 1, 11, 4, 5])
        for index, expected in enumerate(expected_vectors, 1):
            with self.subTest(vector=index):
                machine = execute(f"vector_{index}")
                actual = [machine.memory[i] for i in range(100, 106)]
                self.assertEqual(actual, expected)
                self.assertEqual(machine.executed, 24)

    def test_boundaries(self):
        """Проверить максимальный 31-битный адрес и константу."""
        commands = [{"op": "load", "value": 2047},
                    {"op": "write", "address": ADDRESS_MAX},
                    {"op": "read", "address": ADDRESS_MAX},
                    {"op": "popcnt", "address": 0}]
        machine = Machine(binary(commands))
        machine.run()
        self.assertEqual(machine.memory, {ADDRESS_MAX: 2047, 0: 11})
        self.assertEqual(machine.accumulator, 2047)

    def test_unwritten(self):
        """Проверить нулевое значение незаписанной ячейки."""
        machine = Machine(binary([{"op": "read", "address": 0}]))
        machine.run()
        self.assertEqual(machine.accumulator, 0)
        self.assertEqual(machine.memory, {})

    def test_bad_source(self):
        """Отклонить неверные типы, поля и операнды."""
        invalid = [None, {}, [None], [{"op": []}], [{"op": "bad"}],
                   [{"op": "load", "value": True}],
                   [{"op": "load", "value": 2048}],
                   [{"op": "load", "value": -1}],
                   [{"op": "read", "address": ADDRESS_MAX + 1}],
                   [{"op": "read", "address": 1, "extra": 2}],
                   [{"op": "write"}]]
        for source in invalid:
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse_program(source)

    def test_bad_binary(self):
        """Отклонить неизвестные коды, обрывы и резервные биты."""
        for code in (b"\x00", b"\x54", b"\x29\x00",
                     b"\x54\x00\x80", b"\x29\x00\x00\x00\x80"):
            with self.subTest(code=code), self.assertRaises(ValueError):
                Machine(code).run()

    def test_ranges(self):
        """Проверить корректные и ошибочные диапазоны дампа."""
        self.assertEqual(parse_range("100:106"), (100, 106))
        for value in ("x:y", "1", "1:1", "-1:4", "4:2", "1:2147483649"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_range(value)

    def test_cli(self):
        """Запустить оба файла отдельными процессами и проверить CSV."""
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "out" / "vector.bin"
            dump = Path(folder) / "out" / "vector.csv"
            result = subprocess.run(
                [sys.executable, "-m", "src.assembler",
                 str(EXAMPLES / "vector_1.json"), str(target), "-t"],
                cwd=ROOT, capture_output=True, check=True, text=True)
            self.assertIn("108", result.stdout)
            subprocess.run(
                [sys.executable, "-m", "src.interpreter", str(target),
                 str(dump), "-r", "100:106"], cwd=ROOT, check=True,
                capture_output=True)
            with dump.open(newline="") as source:
                rows = list(csv.DictReader(source))
            self.assertEqual([int(row["address"]) for row in rows],
                             list(range(100, 106)))
            self.assertEqual([int(row["value"]) for row in rows],
                             [0, 1, 1, 2, 3, 4])


if __name__ == "__main__":
    unittest.main()
