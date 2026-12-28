from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from app.migrate import SQL_FOLDER, migrate


def query(database_url, statement):
    with psycopg.connect(database_url) as connection:
        return connection.execute(statement).fetchall()


def applied(database_url):
    rows = query(database_url, "SELECT nombre FROM migraciones")
    return sorted(name for (name,) in rows)


def test_creates_the_tables_in_an_empty_database(empty_database):
    migrate(empty_database, SQL_FOLDER)

    assert query(empty_database, "SELECT * FROM usuarios") == []
    assert query(empty_database, "SELECT * FROM actividades") == []


def test_running_it_again_keeps_the_data(empty_database, tmp_path):
    (tmp_path / "001.sql").write_text(
        "CREATE TABLE a (x int); INSERT INTO a VALUES (1)"
    )
    migrate(empty_database, tmp_path)
    migrate(empty_database, tmp_path)

    assert query(empty_database, "SELECT x FROM a") == [(1,)]


def test_applies_only_the_new_file(empty_database, tmp_path):
    (tmp_path / "001.sql").write_text("CREATE TABLE a (x int)")
    migrate(empty_database, tmp_path)
    (tmp_path / "002.sql").write_text("ALTER TABLE a ADD y int")
    migrate(empty_database, tmp_path)

    assert applied(empty_database) == ["001.sql", "002.sql"]
    assert query(empty_database, "SELECT x, y FROM a") == []


def test_a_failed_file_leaves_nothing_behind(empty_database, tmp_path):
    (tmp_path / "001.sql").write_text("CREATE TABLE a (x int)")
    (tmp_path / "002.sql").write_text("CREATE TABLE b (x int); SELECT 1 / 0")

    with pytest.raises(psycopg.errors.DivisionByZero):
        migrate(empty_database, tmp_path)

    assert applied(empty_database) == ["001.sql"]
    assert query(empty_database, "SELECT to_regclass('b')") == [(None,)]


def test_a_file_that_cannot_be_recorded_is_undone(empty_database, tmp_path):
    # Without its table, recording the file fails after running it
    (tmp_path / "001.sql").write_text(
        "CREATE TABLE a (x int); DROP TABLE migraciones"
    )

    with pytest.raises(psycopg.errors.UndefinedTable):
        migrate(empty_database, tmp_path)

    assert applied(empty_database) == []
    assert query(empty_database, "SELECT to_regclass('a')") == [(None,)]


def test_rejects_a_file_older_than_one_already_applied(
    empty_database, tmp_path
):
    (tmp_path / "001.sql").write_text("CREATE TABLE a (x int)")
    (tmp_path / "003.sql").write_text("CREATE TABLE c (x int)")
    migrate(empty_database, tmp_path)
    (tmp_path / "002.sql").write_text("CREATE TABLE b (x int)")

    with pytest.raises(RuntimeError, match="002.sql"):
        migrate(empty_database, tmp_path)

    assert applied(empty_database) == ["001.sql", "003.sql"]


def test_two_migrations_at_once_apply_each_file_once(empty_database, tmp_path):
    # The pause makes both runs overlap
    (tmp_path / "001.sql").write_text(
        "CREATE TABLE a (x int);"
        "SELECT pg_sleep(0.5);"
        "INSERT INTO a VALUES (1)"
    )

    with ThreadPoolExecutor() as executor:
        runs = [
            executor.submit(migrate, empty_database, tmp_path)
            for _ in range(2)
        ]
        for run in runs:
            run.result()

    assert query(empty_database, "SELECT x FROM a") == [(1,)]
