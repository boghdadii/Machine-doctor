import random
from locust import HttpUser, task, between


class FactorySensorUser(HttpUser):
    wait_time = between(0.1, 0.5)

    @task(9)
    def send_normal_reading(self):
        payload = {
            "machine_type": random.choice(["L", "M", "H"]),
            "air_temperature": round(random.uniform(296.0, 302.0), 1),
            "process_temperature": round(random.uniform(307.0, 312.0), 1),
            "rotational_speed": round(random.uniform(1350.0, 1750.0), 1),
            "torque": round(random.uniform(30.0, 50.0), 1),
            "tool_wear": round(random.uniform(0.0, 180.0), 1),
        }
        self.client.post("/predict", json=payload)

    @task(1)
    def send_risky_reading(self):
        payload = {
            "machine_type": "L",
            "air_temperature": round(random.uniform(302.0, 305.0), 1),
            "process_temperature": round(random.uniform(311.0, 314.0), 1),
            "rotational_speed": round(random.uniform(1150.0, 1350.0), 1),
            "torque": round(random.uniform(60.0, 75.0), 1),
            "tool_wear": round(random.uniform(200.0, 250.0), 1),
        }
        self.client.post("/predict", json=payload)
