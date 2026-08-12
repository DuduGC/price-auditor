import pytest

from src.database import create_db_engine


@pytest.fixture
def db_connection():
    engine = create_db_engine()

    connection = engine.connect()
    transaction = connection.begin()

    yield connection

    transaction.rollback()
    connection.close()