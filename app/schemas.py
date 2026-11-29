from typing import Literal
from pydantic import BaseModel, Field


class SensorReading(BaseModel):
    machine_type: Literal["L", "M", "H"] = Field(..., description="Machine quality tier: L, M, or H")
    air_temperature: float = Field(..., ge=250.0, le=350.0, description="Air temperature in Kelvin")
    process_temperature: float = Field(..., ge=250.0, le=400.0, description="Process temperature in Kelvin")
    rotational_speed: float = Field(..., ge=0.0, le=5000.0, description="Rotational speed in RPM")
    torque: float = Field(..., ge=0.0, le=200.0, description="Torque in Nm")
    tool_wear: float = Field(..., ge=0.0, le=500.0, description="Tool wear in minutes")


class PredictionResponse(BaseModel):
    failure_prediction: int
    failure_probability: float
    risk_level: Literal["low", "medium", "high"]
