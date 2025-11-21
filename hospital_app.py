"""
Приложение для БД «Больница» (Модуль 18, ч.2, задание 1).

Функции:
- Вставка строк в таблицы БД;
- Обновление строк (с подтверждением при обновлении всех строк);
- Удаление строк (с подтверждением при удалении всех строк);
- Отчёты:
  • Полные имена врачей и их специализации,
  • Фамилии и зарплаты врачей, которые не в отпуске,
  • Названия палат в конкретном отделении,
  • Названия отделений (без повторений), спонсируемых конкретной компанией,
  • Все пожертвования за указанный месяц: отделение, спонсор, сумма, дата,
  • Фамилии врачей с указанием отделений, где они проводят обследования.

БД: SQLite-файл hospital.db (можно изменить переменную DB_NAME).
"""

import sqlite3
from textwrap import dedent

DB_NAME = "hospital.db"


# ================== ОБЩИЕ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==================

def get_connection():
    """Создаёт соединение с базой."""
    return sqlite3.connect(DB_NAME)


def input_non_empty(prompt: str) -> str:
    """Запрос строки, запрещая пустой ввод."""
    while True:
        value = input(prompt).strip()
        if value:
            return value
        print("Поле не может быть пустым. Повторите ввод.")


def yes_no(prompt: str) -> bool:
    """Запрос yes/no. True для yes, False для no."""
    while True:
        ans = input(prompt + " (yes/no): ").strip().lower()
        if ans in ("yes", "y"):
            return True
        if ans in ("no", "n"):
            return False
        print("Введите yes или no.")


# ================== РАБОТА СО СТРУКТУРОЙ ТАБЛИЦ ==================

def list_tables(conn):
    """Возвращает список пользовательских таблиц."""
    cur = conn.cursor()
    cur.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name
    """)
    return [row[0] for row in cur.fetchall()]


def choose_table(conn):
    """Выбор таблицы из списка."""
    tables = list_tables(conn)
    if not tables:
        print("В базе нет таблиц.")
        return None

    print("\nДоступные таблицы:")
    for idx, t in enumerate(tables, start=1):
        print(f"{idx}. {t}")

    while True:
        try:
            choice = int(input("Выберите таблицу (0 - отмена): "))
        except ValueError:
            print("Введите число.")
            continue

        if choice == 0:
            return None
        if 1 <= choice <= len(tables):
            return tables[choice - 1]
        print("Некорректный выбор.")


def get_columns(conn, table_name):
    """
    Возвращает список словарей с описанием столбцов:
    [{'cid':..., 'name':..., 'type':..., 'notnull':..., 'dflt_value':..., 'pk':...}, ...]
    """
    cur = conn.cursor()
    cur.execute(f"PRAGMA table_info({table_name})")
    cols = []
    for cid, name, col_type, notnull, dflt_value, pk in cur.fetchall():
        cols.append({
            "cid": cid,
            "name": name,
            "type": col_type,
            "notnull": notnull,
            "dflt_value": dflt_value,
            "pk": pk
        })
    return cols


def print_columns(cols):
    """Красиво выводит список столбцов."""
    print("Столбцы таблицы:")
    for c in cols:
        pk_flag = " PK" if c["pk"] else ""
        print(f"- {c['name']} ({c['type']}){pk_flag}")


# ================== ВСТАВКА / ОБНОВЛЕНИЕ / УДАЛЕНИЕ ==================

def insert_row(conn):
    """Вставка строки в выбранную таблицу."""
    print("\n=== ВСТАВКА СТРОКИ ===")
    table = choose_table(conn)
    if not table:
        return

    cols = get_columns(conn, table)
    if not cols:
        print("Не удалось получить столбцы таблицы.")
        return

    print_columns(cols)
    print("Введите значения для новой строки (Enter = NULL).")

    col_names = [c["name"] for c in cols]
    values = []

    for c in cols:
        name = c["name"]
        v = input(f"{name}: ").strip()
        if v == "":
            values.append(None)
        else:
            values.append(v)

    placeholders = ", ".join(["?"] * len(col_names))
    col_list = ", ".join(col_names)
    sql = f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})"

    try:
        conn.execute(sql, values)
        conn.commit()
        print("Строка успешно вставлена.")
    except Exception as e:
        print("Ошибка при вставке:", e)


def update_rows(conn):
    """Обновление строк в выбранной таблице."""
    print("\n=== ОБНОВЛЕНИЕ СТРОК ===")
    table = choose_table(conn)
    if not table:
        return

    cols = get_columns(conn, table)
    if not cols:
        print("Не удалось получить столбцы.")
        return

    print_columns(cols)
    print("Введите новые значения для нужных столбцов (Enter = не изменять).")

    set_parts = []
    params = []
    for c in cols:
        col_name = c["name"]
        new_val = input(f"Новое значение для {col_name} (Enter - пропустить): ").strip()
        if new_val != "":
            set_parts.append(f"{col_name} = ?")
            params.append(new_val)

    if not set_parts:
        print("Ни одно поле не выбрано для обновления.")
        return

    set_clause = ", ".join(set_parts)
    where = input("Условие WHERE (без слова WHERE, Enter = все строки): ").strip()

    if where == "":
        print("\nВНИМАНИЕ: будет выполнено ОБНОВЛЕНИЕ ВСЕХ СТРОК В ТАБЛИЦЕ!")
        if not yes_no("Вы уверены, что хотите продолжить?"):
            print("Обновление отменено.")
            return
        sql = f"UPDATE {table} SET {set_clause}"
    else:
        sql = f"UPDATE {table} SET {set_clause} WHERE {where}"

    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        print(f"Обновлено строк: {cur.rowcount}")
    except Exception as e:
        print("Ошибка при обновлении:", e)


def delete_rows(conn):
    """Удаление строк из выбранной таблицы."""
    print("\n=== УДАЛЕНИЕ СТРОК ===")
    table = choose_table(conn)
    if not table:
        return

    where = input("Условие WHERE (без слова WHERE, Enter = все строки): ").strip()

    if where == "":
        print("\nВНИМАНИЕ: будет выполнено УДАЛЕНИЕ ВСЕХ СТРОК ИЗ ТАБЛИЦЫ!")
        if not yes_no("Вы уверены, что хотите продолжить?"):
            print("Удаление отменено.")
            return
        sql = f"DELETE FROM {table}"
    else:
        sql = f"DELETE FROM {table} WHERE {where}"

    try:
        cur = conn.cursor()
        cur.execute(sql)
        conn.commit()
        print(f"Удалено строк: {cur.rowcount}")
    except Exception as e:
        print("Ошибка при удалении:", e)


# ================== ОТЧЁТЫ ПО ЗАДАНИЮ ==================

def report_doctors_fullname_specialization(conn):
    """
    • Вывести полные имена врачей и их специализации.

    Таблица Doctors(last_name, first_name, middle_name, specialization).
    """
    print("\n=== Отчёт: Полные имена врачей и их специализации ===")
    sql = dedent("""
        SELECT
            last_name || ' ' || first_name || ' ' || COALESCE(middle_name, '') AS full_name,
            specialization
        FROM Doctors
        ORDER BY last_name, first_name, middle_name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        if not rows:
            print("Данные не найдены.")
            return
        for full_name, spec in rows:
            print(f"{full_name} — {spec}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def report_doctors_salary_not_on_vacation(conn):
    """
    • Вывести фамилии и зарплаты (ставка + надбавка) врачей, которые не находятся в отпуске.

    Таблица Doctors(last_name, rate, allowance, on_vacation INTEGER 0/1).
    """
    print("\n=== Отчёт: Зарплаты врачей, которые не в отпуске ===")
    sql = dedent("""
        SELECT
            last_name,
            rate + allowance AS salary
        FROM Doctors
        WHERE on_vacation = 0
        ORDER BY last_name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        if not rows:
            print("Данные не найдены.")
            return
        for last_name, salary in rows:
            print(f"{last_name} — {salary}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def report_wards_in_department(conn):
    """
    • Вывести названия палат, которые находятся в конкретном отделении.

    Таблицы:
      Departments(id, name)
      Wards(id, name, department_id)
    """
    print("\n=== Отчёт: Палаты в конкретном отделении ===")
    dept_name = input_non_empty("Введите название отделения: ")

    sql = dedent("""
        SELECT w.name
        FROM Wards w
        JOIN Departments d ON w.department_id = d.id
        WHERE d.name = ?
        ORDER BY w.name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql, (dept_name,))
        rows = cur.fetchall()
        if not rows:
            print("Палаты не найдены (возможно, нет такого отделения или нет палат).")
            return
        print(f"Палаты в отделении «{dept_name}»:")
        for (ward_name,) in rows:
            print(f"- {ward_name}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def report_departments_by_sponsor(conn):
    """
    • Вывести названия отделений без повторений, которые спонсируются конкретной компанией.

    Таблицы:
      Departments(id, name)
      Sponsors(id, name)
      Donations(id, department_id, sponsor_id, amount, donate_date)
    """
    print("\n=== Отчёт: Отделения, спонсируемые конкретной компанией ===")
    sponsor_name = input_non_empty("Введите название спонсора (компании): ")

    sql = dedent("""
        SELECT DISTINCT d.name
        FROM Departments d
        JOIN Donations dn ON dn.department_id = d.id
        JOIN Sponsors s   ON dn.sponsor_id   = s.id
        WHERE s.name = ?
        ORDER BY d.name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql, (sponsor_name,))
        rows = cur.fetchall()
        if not rows:
            print("Отделения не найдены для данного спонсора.")
            return
        print(f"Отделения, спонсируемые компанией «{sponsor_name}»:")
        for (dept_name,) in rows:
            print(f"- {dept_name}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def report_donations_by_month(conn):
    """
    • Вывести все пожертвования за указанный месяц:
      отделение, спонсор, сумма пожертвования, дата пожертвования.

    Предполагается, что donate_date в формате YYYY-MM-DD,
    и мы фильтруем по YYYY-MM.
    """
    print("\n=== Отчёт: Пожертвования за указанный месяц ===")
    ym = input_non_empty("Введите месяц в формате ГГГГ-ММ (например, 2025-03): ")

    sql = dedent("""
        SELECT
            d.name AS department,
            s.name AS sponsor,
            dn.amount,
            dn.donate_date
        FROM Donations dn
        JOIN Departments d ON dn.department_id = d.id
        JOIN Sponsors   s ON dn.sponsor_id    = s.id
        WHERE strftime('%Y-%m', dn.donate_date) = ?
        ORDER BY dn.donate_date, d.name, s.name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql, (ym,))
        rows = cur.fetchall()
        if not rows:
            print("Пожертвования за указанный месяц не найдены.")
            return
        print(f"Пожертвования за {ym}:")
        for dept, sponsor, amount, date in rows:
            print(f"{date}: отделение «{dept}», спонсор «{sponsor}», сумма {amount}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def report_doctors_departments_exams(conn):
    """
    • Вывести фамилии врачей с указанием отделений, в которых они проводят обследования.

    Таблицы:
      Doctors(id, last_name, ...)
      Departments(id, name)
      Examinations(id, doctor_id, department_id, ...)
    """
    print("\n=== Отчёт: Врачи и отделения, где они проводят обследования ===")
    sql = dedent("""
        SELECT DISTINCT
            doc.last_name,
            dept.name AS department
        FROM Examinations e
        JOIN Doctors     doc  ON e.doctor_id     = doc.id
        JOIN Departments dept ON e.department_id = dept.id
        ORDER BY doc.last_name, dept.name
    """)
    cur = conn.cursor()
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        if not rows:
            print("Данные не найдены.")
            return

        current_doctor = None
        for last_name, dept_name in rows:
            if last_name != current_doctor:
                if current_doctor is not None:
                    print()
                print(f"Доктор {last_name}:")
                current_doctor = last_name
            print(f"  - {dept_name}")
    except Exception as e:
        print("Ошибка при выполнении отчёта:", e)


def reports_menu(conn):
    """Меню отчётов."""
    while True:
        print("\n===== ОТЧЁТЫ БД «БОЛЬНИЦА» =====")
        print("1. Полные имена врачей и их специализации")
        print("2. Фамилии и зарплаты врачей, не находящихся в отпуске")
        print("3. Названия палат в конкретном отделении")
        print("4. Отделения (без повторений), спонсируемые конкретной компанией")
        print("5. Все пожертвования за указанный месяц")
        print("6. Фамилии врачей и отделения, где они проводят обследования")
        print("0. Назад в главное меню")
        choice = input("Выберите пункт: ").strip()

        if choice == "1":
            report_doctors_fullname_specialization(conn)
        elif choice == "2":
            report_doctors_salary_not_on_vacation(conn)
        elif choice == "3":
            report_wards_in_department(conn)
        elif choice == "4":
            report_departments_by_sponsor(conn)
        elif choice == "5":
            report_donations_by_month(conn)
        elif choice == "6":
            report_doctors_departments_exams(conn)
        elif choice == "0":
            break
        else:
            print("Некорректный пункт меню.")


# ================== ГЛАВНОЕ МЕНЮ ПРИЛОЖЕНИЯ ==================

def main_menu():
    conn = get_connection()
    print("=== Приложение для БД «Больница» (SQLite) ===")
    print(f"Файл базы данных: {DB_NAME}")

    try:
        while True:
            print("\n===== ГЛАВНОЕ МЕНЮ =====")
            print("1. Вставить строку в таблицу")
            print("2. Обновить строки в таблице")
            print("3. Удалить строки из таблицы")
            print("4. Отчёты")
            print("0. Выход")
            choice = input("Выберите пункт меню: ").strip()

            if choice == "1":
                insert_row(conn)
            elif choice == "2":
                update_rows(conn)
            elif choice == "3":
                delete_rows(conn)
            elif choice == "4":
                reports_menu(conn)
            elif choice == "0":
                print("Завершение работы.")
                break
            else:
                print("Некорректный пункт меню, попробуйте ещё раз.")
    finally:
        conn.close()


if __name__ == "__main__":
    main_menu()
