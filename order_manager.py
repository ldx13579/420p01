import json
import os
import random
import string
from datetime import date, time
from models import Order


class OrderError(Exception):
    pass


class OrderNotFoundError(OrderError):
    pass


class OrderAlreadyCancelledError(OrderError):
    pass


class DuplicateBookingError(OrderError):
    pass


class InvalidOrderError(OrderError):
    pass


class OrderManager:
    def __init__(self, data_file=None):
        self.orders = []
        self.data_file = data_file
        
        if data_file and os.path.exists(data_file):
            self.load_from_file(data_file)

    def generate_order_id(self):
        chars = string.ascii_uppercase + string.digits
        return ''.join(random.choice(chars) for _ in range(8))

    def _has_existing_booking(self, id_number, train_number, travel_date):
        for order in self.orders:
            if (order.id_number == id_number and
                order.train_number == train_number and
                order.travel_date == travel_date and
                order.status == "已支付"):
                return True
        return False

    def save_to_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        data = [order.to_dict() for order in self.orders]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def load_from_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        if not os.path.exists(filepath):
            self.orders = []
            return True
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.orders = []
        for item in data:
            self.orders.append(Order.from_dict(item))
        return True

    def create_order(
        self,
        train_number,
        departure_station,
        arrival_station,
        travel_date,
        departure_time,
        passenger_name,
        id_number,
        seat_number,
        price,
    ):
        if not all([train_number, departure_station, arrival_station, 
                    travel_date, passenger_name, id_number, seat_number]):
            raise InvalidOrderError("订单信息不完整")

        if self._has_existing_booking(id_number, train_number, travel_date):
            raise DuplicateBookingError(
                f"乘客 {passenger_name} (身份证: {id_number}) "
                f"已购买 {train_number} 次列车 {travel_date} 的车票，"
                f"每人每车次限购车票一张"
            )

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
        
        if self.data_file:
            self.save_to_file()
        
        return order

    def get_order_by_id(self, order_id):
        if not order_id:
            return None
        for order in self.orders:
            if order.order_id == order_id:
                return order
        return None

    def get_orders_by_passenger(self, id_number):
        if not id_number:
            return []
        return [o for o in self.orders if o.id_number == id_number]

    def cancel_order(self, order_id):
        order = self.get_order_by_id(order_id)
        
        if order is None:
            raise OrderNotFoundError(f"订单 {order_id} 不存在")
        
        if order.status == "已退票":
            raise OrderAlreadyCancelledError(f"订单 {order_id} 已退票，无法重复取消")
        
        order.status = "已退票"
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def get_all_orders(self):
        return self.orders.copy()
