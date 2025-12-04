# SPDX-FileCopyrightText: 2025 Tim Cocks for Adafruit Industries
#
# SPDX-License-Identifier: MIT
from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import Column, Integer, Float, String, DateTime, create_engine
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class SensorReading(Base):
    """
    Database model for sensor readings.
    """

    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    datetime = Column(DateTime, nullable=False, default=datetime.now(ZoneInfo("America/Chicago")))
    user_name = Column(String(100), nullable=False)
    bpm = Column(Float, nullable=True)  # Heart rate
    temp_f = Column(Float, nullable=True) # body temp
    # temp_room_f = Column(Float, nullable=True)
    # humidity = Column(Float, nullable=True)  # Percentage

    def __repr__(self):
        return (
            f"<SensorReading(user='{self.user_name}', "
            f"datetime='{self.datetime}', "
            f"bpm={self.bpm}, "
            f"temp_f={self.temp_f})>"
        )


if __name__ == "__main__":

    def create_database(db_url="sqlite:///sensor_data.db"):
        """Create the database and all tables."""
        engine = create_engine(db_url, echo=True)

        # Create all tables
        Base.metadata.create_all(engine)

        print(f"Database created successfully at: {db_url}")
        return engine

    # Create the database when script is run directly
    create_database()
