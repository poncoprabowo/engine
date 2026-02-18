from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from geoalchemy2 import Geometry
from db.base import Base


class Node(Base):
    __tablename__ = "nodes"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True, nullable=False)

    pressure = Column(Float)
    baseline = Column(Float)
    loss = Column(Float)
    state = Column(String)

    raw_location = Column(Geometry("POINT", srid=4326))
    snapped_location = Column(Geometry("POINT", srid=4326))
    km_position = Column(Float)

    created_at = Column(DateTime, server_default=func.now())
    last_seen = Column(DateTime)
