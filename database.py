import sys
from pathlib import Path

from sqlalchemy import URL, Column, Float, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


Base = declarative_base()


class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True)
    crop = Column(String, nullable=False)
    year = Column(Integer, nullable=False)
    area = Column(Float, nullable=False)
    yield_per_hectare = Column(Float, nullable=False)
    waste_percent = Column(Float, nullable=False)
    costs_thousands = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False)


def db_path():
    program = sys.executable if getattr(sys, "frozen", False) else __file__
    return Path(program).resolve().with_name("harvest.db")


engine = create_engine(URL.create("sqlite", database=str(db_path())))
Session = sessionmaker(bind=engine)


def initialize_database():
    Base.metadata.create_all(engine)
