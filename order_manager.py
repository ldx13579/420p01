import uuid
from datetime import date, time
from typing import List, Optional
from models import Order


class OrderManager:
    def __init__(self):
        self.orders: List[Order] = []

    def generate_order_id(self) -> str:
        return str(uuid.uuid4())[:8].upper()

    def create_order(
        self,
        train_number: str,
        departure_station: str,
        arrival_station: str,
        travel_date: date,
        departure_time: time,
        passenger_name: str,
        id_number: str,
        seat_number: str,
        price: float,
    ) -> Order:
        order_id = self.generate_order_id()
        order = Order(
            order_id=order_id,
            train_number=train_number,
            departure_station=departure_station,
            arrival_station=arrival_station,
            travel_date=travel_date,
            departure_time=departure_time,
            passenger_name=passenger_name,
            id_number=id_number,
            seat_number=seat_number,
            price=price,
            status="已支付",
        )
        self.orders.append(order)
        return order

    def get_order_by_id(self, order_id: str) -> Optional[Order]:
        for order in self.orders:
            if order.order_id == order_id:
                return order
        return None

    def get_orders_by_passenger(self, id_number: str) -> List[Order]:
        return [o for o in self.orders if o.id_number == id_number]

    def cancel_order(self, order_id: str) -> bool:
        order = self.get_order_by_id(order_id)
        if order and order.status == "已支付":
            order.status = "已退票"
            return True
        return False

    def get_all_orders(self) -> List[Order]:
        return self.orders
