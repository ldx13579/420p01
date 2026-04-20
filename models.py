from dataclasses import dataclass
from datetime import date, time
from typing import Optional


@dataclass
class Train:
    train_number: str
    departure_station: str
    arrival_station: str
    travel_date: date
    departure_time: time
    arrival_time: time
    price: float
    total_seats: int
    available_seats: int

    def has_available_seats(self, count: int = 1) -> bool:
        return self.available_seats >= count


@dataclass
class Order:
    order_id: str
    train_number: str
    departure_station: str
    arrival_station: str
    travel_date: date
    departure_time: time
    passenger_name: str
    id_number: str
    seat_number: str
    price: float
    status: str = "已支付"
