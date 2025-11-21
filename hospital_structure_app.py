"""
Приложение для работы со СТРУКТУРОЙ БД «Больница»
(Модуль 18, ч.2, задание 2).

Функционал по заданию:
- Отображать названия всех таблиц;
- Отображать названия столбцов конкретной таблицы;
- Отображать названия столбцов и их типы для конкретной таблицы;
- Отображать связи между таблицами;
- Создавать таблицы;
- Удалять таблицы;
- Добавлять столбцы;
- Обновлять столбцы (в учебной версии — переименование столбца);
- Удалять столбцы (в учебной версии — не реализовано из-за ограничений SQLite);
- Добавлять связи между таблицами (через добавление нового столбца с FOREIGN KEY);
- Удалять связи между таблицами (в учебной версии — не реализовано из-за ограничений SQLite).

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


# ================== ИНФОРМАЦИЯ О СТРУКТУРЕ ==================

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


def show_all_tables(conn):
    """Отображает названия всех таблиц."""
    print("\n=== СПИСОК ТАБЛИЦ БД ===")
    tables = list_tables(conn)
    if not tables:
        print("В базе нет ни одной пользовательской таблицы.")
        return
    for t in tables:
        print(f"- {t}")


def choose_table(conn):
    """Выбор таблицы пользователем."""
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


def show_columns_names(conn):
    """Отображает названия столбцов выбранной таблицы."""
    print("\n=== НАЗВАНИЯ СТОЛБЦОВ ТАБЛИЦЫ ===")
    table = choose_table(conn)
    if not table:
        return

    cols = get_columns(conn, table)
    if not cols:
        print("Не удалось получить столбцы таблицы.")
        return

    print(f"Таблица: {table}")
    for c in cols:
        print(f"- {c['name']}")


def show_columns_names_and_types(conn):
    """Отображает названия столбцов и их типы выбранной таблицы."""
    print("\n=== СТОЛБЦЫ И ТИПЫ ТАБЛИЦЫ ===")
    table = choose_table(conn)
    if not table:
        return

    cols = get_columns(conn, table)
    if not cols:
        print("Не удалось получить столбцы таблицы.")
        return

    print(f"Таблица: {table}")
    for c in cols:
        pk_flag = " PK" if c["pk"] else ""
        nn_flag = " NOT NULL" if c["notnull"] else ""
        default = f" DEFAULT {c['dflt_value']}" if c["dflt_value"] is not None else ""
        print(f"- {c['name']} {c['type']}{pk_flag}{nn_flag}{default}")


def show_relations(conn):
    """Отображает связи (FOREIGN KEY) между таблицами."""
    print("\n=== СВЯЗИ МЕЖДУ ТАБЛИЦАМИ (FOREIGN KEY) ===")
    tables = list_tables(conn)
    if not tables:
        print("В базе нет таблиц.")
        return

    cur = conn.cursor()
    found_any = False

    for table in tables:
        cur.execute(f"PRAGMA foreign_key_list({table})")
        rows = cur.fetchall()
        if not rows:
            continue

        found_any = True
        print(f"\nТаблица {table}:")
        for row in rows:
            # PRAGMA foreign_key_list:
            # (id, seq, table, from, to, on_update, on_delete, match)
            _, _, ref_table, from_col, to_col, on_update, on_delete, match = row
            print(f"  {table}.{from_col} -> {ref_table}.{to_col} "
                  f"(ON UPDATE {on_update}, ON DELETE {on_delete}, MATCH {match})")

    if not found_any:
        print("В базе не найдено ни одной связи (FOREIGN KEY).")


# ================== ОПЕРАЦИИ С ТАБЛИЦАМИ ==================

def create_table(conn):
    """Создание новой таблицы (упрощённый конструктор)."""
    print("\n=== СОЗДАНИЕ НОВОЙ ТАБЛИЦЫ ===")
    table_name = input_non_empty("Имя новой таблицы: ")

    # Проверим, нет ли уже такой таблицы
    if table_name in list_tables(conn):
        print("Таблица с таким именем уже существует.")
        return

    try:
        num_cols = int(input("Количество столбцов (без учёта autoincrement id, если не нужен): "))
    except ValueError:
        print("Некорректное число столбцов.")
        return

    if num_cols <= 0:
        print("Количество столбцов должно быть положительным.")
        return

    columns_defs = []
    for i in range(num_cols):
        print(f"\nСтолбец {i + 1}:")
        col_name = input_non_empty("  Имя столбца: ")
        col_type = input_non_empty("  Тип столбца (INTEGER, TEXT, REAL, NUMERIC и т.п.): ")

        is_pk = yes_no("  Сделать этот столбец PRIMARY KEY?")
        not_null = yes_no("  Сделать этот столбец NOT NULL?")
        default = input("  Значение по умолчанию (Enter - без DEFAULT): ").strip()

        col_def = f"{col_name} {col_type}"
        if is_pk:
            col_def += " PRIMARY KEY"
        if not_null:
            col_def += " NOT NULL"
        if default != "":
            col_def += f" DEFAULT {default}"

        columns_defs.append(col_def)

    create_sql = f"CREATE TABLE {table_name} (\n  " + ",\n  ".join(columns_defs) + "\n);"

    print("\nБудет выполнена команда:")
    print(create_sql)
    if not yes_no("Выполнить создание таблицы?"):
        print("Создание таблицы отменено.")
        return

    try:
        conn.execute(create_sql)
        conn.commit()
        print("Таблица успешно создана.")
    except Exception as e:
        print("Ошибка при создании таблицы:", e)


def drop_table(conn):
    """Удаление (DROP) таблицы."""
    print("\n=== УДАЛЕНИЕ ТАБЛИЦЫ ===")
    table = choose_table(conn)
    if not table:
        return

    print(f"Вы действительно хотите удалить таблицу {table}? Это действие необратимо.")
    if not yes_no("Удалить таблицу"):
        print("Удаление отменено.")
        return

    try:
        conn.execute(f"DROP TABLE {table}")
        conn.commit()
        print("Таблица удалена.")
    except Exception as e:
        print("Ошибка при удалении таблицы:", e)


# ================== ОПЕРАЦИИ СО СТОЛБЦАМИ ==================

def add_column(conn):
    """Добавить столбец в таблицу (ALTER TABLE ADD COLUMN)."""
    print("\n=== ДОБАВЛЕНИЕ СТОЛБЦА ===")
    table = choose_table(conn)
    if not table:
        return

    col_name = input_non_empty("Имя нового столбца: ")
    col_type = input_non_empty("Тип нового столбца: ")

    not_null = yes_no("Сделать столбец NOT NULL?")
    default = input("Значение по умолчанию (Enter - без DEFAULT): ").strip()

    col_def = f"{col_name} {col_type}"
    if not_null:
        col_def += " NOT NULL"
    if default != "":
        col_def += f" DEFAULT {default}"

    sql = f"ALTER TABLE {table} ADD COLUMN {col_def}"

    print("\nБудет выполнена команда:")
    print(sql)
    if not yes_no("Выполнить добавление столбца?"):
        print("Операция отменена.")
        return

    try:
        conn.execute(sql)
        conn.commit()
        print("Столбец добавлен.")
    except Exception as e:
        print("Ошибка при добавлении столбца:", e)


def rename_column(conn):
    """
    Обновление столбца в учебной версии — переименование (ALTER TABLE RENAME COLUMN).
    Изменение типа столбца в SQLite делается через пересоздание таблицы, здесь не реализовано.
    """
    print("\n=== ПЕРЕИМЕНОВАНИЕ СТОЛБЦА ===")
    table = choose_table(conn)
    if not table:
        return

    cols = get_columns(conn, table)
    if not cols:
        print("Не удалось получить список столбцов.")
        return

    print(f"Текущие столбцы таблицы {table}:")
    for c in cols:
        print(f"- {c['name']} ({c['type']})")

    old_name = input_non_empty("Введите текущее имя столбца: ")
    new_name = input_non_empty("Введите новое имя столбца: ")

    sql = f"ALTER TABLE {table} RENAME COLUMN {old_name} TO {new_name}"

    print("\nБудет выполнена команда:")
    print(sql)
    if not yes_no("Выполнить переименование столбца?"):
        print("Операция отменена.")
        return

    try:
        conn.execute(sql)
        conn.commit()
        print("Столбец переименован.")
    except Exception as e:
        print("Ошибка при переименовании столбца:", e)


def drop_column(conn):
    """
    Удаление столбца.
    В SQLite нет простой команды ALTER TABLE DROP COLUMN для всех версий.
    Корректное удаление требует пересоздания таблицы:
    - создать временную таблицу без этого столбца,
    - скопировать данные,
    - удалить старую,
    - переименовать временную.

    В учебной версии выдаём сообщение.
    """
    print("\n=== УДАЛЕНИЕ СТОЛБЦА ===")
    table = choose_table(conn)
    if not table:
        return

    print("Удаление столбцов в SQLite требует пересоздания таблицы.")
    print("В данной учебной программе эта операция не реализована,")
    print("чтобы не усложнять код миграциями схемы.")
    print("Вы можете удалить столбец вручную через SQL, если это необходимо.")


# ================== ОПЕРАЦИИ СО СВЯЗЯМИ (FOREIGN KEY) ==================

def add_relation(conn):
    """
    Добавление связи между таблицами.
    В учебной версии: добавляем НОВЫЙ столбец с FOREIGN KEY.
    ALTER TABLE existing_table ADD COLUMN col_name TYPE REFERENCES ref_table(ref_col).
    """
    print("\n=== ДОБАВЛЕНИЕ СВЯЗИ (FOREIGN KEY) ===")
    from_table = choose_table(conn)
    if not from_table:
        return

    to_table = choose_table(conn)
    if not to_table:
        return

    # Список столбцов целевой таблицы
    to_cols = get_columns(conn, to_table)
    if not to_cols:
        print("Не удалось получить столбцы целевой таблицы.")
        return

    print(f"\nСтолбцы таблицы {to_table}:")
    for c in to_cols:
        print(f"- {c['name']} ({c['type']})")

    ref_col = input_non_empty("Имя столбца целевой таблицы, на который будет ссылка: ")

    # Новый столбец в исходной таблице
    new_col_name = input_non_empty(f"Имя нового столбца в таблице {from_table} (FK): ")
    new_col_type = input_non_empty("Тип нового столбца (как у ключа, например INTEGER): ")

    not_null = yes_no("Сделать этот столбец NOT NULL?")
    on_delete = input("ON DELETE (CASCADE/SET NULL/RESTRICT, Enter - без указания): ").strip().upper()
    on_update = input("ON UPDATE (CASCADE/SET NULL/RESTRICT, Enter - без указания): ").strip().upper()

    col_def = f"{new_col_name} {new_col_type} REFERENCES {to_table}({ref_col})"
    if on_delete:
        col_def += f" ON DELETE {on_delete}"
    if on_update:
        col_def += f" ON UPDATE {on_update}"
    if not_null:
        col_def += " NOT NULL"

    sql = f"ALTER TABLE {from_table} ADD COLUMN {col_def}"

    print("\nБудет выполнена команда:")
    print(sql)
    if not yes_no("Выполнить добавление связи (столбца с FOREIGN KEY)?"):
        print("Операция отменена.")
        return

    try:
        conn.execute(sql)
        conn.commit()
        print("Связь добавлена (через новый столбец с FOREIGN KEY).")
    except Exception as e:
        print("Ошибка при добавлении связи:", e)


def drop_relation(conn):
    """
    Удаление связи между таблицами.
    В SQLite нет простой ALTER TABLE DROP CONSTRAINT.
    Корректное удаление FOREIGN KEY требует пересоздания таблицы.

    В учебной версии только информируем о существующих связях и
    выводим предупреждение.
    """
    print("\n=== УДАЛЕНИЕ СВЯЗИ (FOREIGN KEY) ===")
    show_relations(conn)
    print("\nУдаление FOREIGN KEY в SQLite требует пересоздания таблиц.")
    print("В данной учебной программе эта операция не реализована.")
    print("Вы можете удалить связь вручную, переписав CREATE TABLE и мигрировав данные.")


# ================== ГЛАВНОЕ МЕНЮ ПРИЛОЖЕНИЯ ==================

def main_menu():
    conn = get_connection()
    print("=== Приложение для структуры БД «Больница» (SQLite) ===")
    print(f"Файл базы данных: {DB_NAME}")

    try:
        while True:
            print("\n===== ГЛАВНОЕ МЕНЮ (СТРУКТУРА БД) =====")
            print("1. Показать все таблицы")
            print("2. Показать столбцы таблицы")
            print("3. Показать столбцы и их типы")
            print("4. Показать связи между таблицами")
            print("5. Создать таблицу")
            print("6. Удалить таблицу")
            print("7. Добавить столбец")
            print("8. Обновить столбец (переименовать)")
            print("9. Удалить столбец (ограничения SQLite)")
            print("10. Добавить связь (FOREIGN KEY)")
            print("11. Удалить связь (FOREIGN KEY)")
            print("0. Выход")
            choice = input("Выберите пункт меню: ").strip()

            if choice == "1":
                show_all_tables(conn)
            elif choice == "2":
                show_columns_names(conn)
            elif choice == "3":
                show_columns_names_and_types(conn)
            elif choice == "4":
                show_relations(conn)
            elif choice == "5":
                create_table(conn)
            elif choice == "6":
                drop_table(conn)
            elif choice == "7":
                add_column(conn)
            elif choice == "8":
                rename_column(conn)
            elif choice == "9":
                drop_column(conn)
            elif choice == "10":
                add_relation(conn)
            elif choice == "11":
                drop_relation(conn)
            elif choice == "0":
                print("Завершение работы.")
                break
            else:
                print("Некорректный пункт меню, попробуйте ещё раз.")
    finally:
        conn.close()


if __name__ == "__main__":
    main_menu()
