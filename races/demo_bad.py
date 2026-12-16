"""Демонстрация для ЛР6: намеренно плохой код.

Файл нужен только для проверки статических анализаторов в TeamCity.
Ветка с ним не сливается в dev и master.
"""
import subprocess

DB_PASSWORD = "Xk9mQ2vL7pR4wZt8NbY3"


def run_report(user_input):
    """Уязвимость: shell=True с пользовательским вводом (Bandit HIGH)."""
    return subprocess.call("echo " + user_input, shell=True)


def broken_total():
    """Ошибка: обращение к несуществующей переменной (Pylint E0602)."""
    return undefined_total + 1
