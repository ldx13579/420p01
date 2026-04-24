import json
import os
import random
import string
from datetime import date, time
from models import Order, OrderStatus, SeatType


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


class ChangeNotAllowedError(OrderError):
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

    def _has_existing_booking(self, id_number, train_number, travel_date, exclude_order_id=None):
        for order in self.orders:
            if exclude_order_id and order.order_id == exclude_order_id:
                continue
            if (order.id_number == id_number and
                order.train_number == train_number and
                order.travel_date == travel_date and
                order.status == OrderStatus.PAID):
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
        seat_type,
        price,
        original_order_id=None,
    ):
        if not all([train_number, departure_station, arrival_station, 
                    travel_date, passenger_name, id_number, seat_number]):
            raise InvalidOrderError("订单信息不完整")

        if self._has_existing_booking(id_number, train_number, travel_date, original_order_id):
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
            seat_type=seat_type,
            price=price,
            status=OrderStatus.PAID,
            original_order_id=original_order_id,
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

    def get_active_orders_by_passenger(self, id_number):
        return [o for o in self.get_orders_by_passenger(id_number) if o.status == OrderStatus.PAID]

    def cancel_order(self, order_id):
        order = self.get_order_by_id(order_id)
        
        if order is None:
            raise OrderNotFoundError(f"订单 {order_id} 不存在")
        
        if order.status == OrderStatus.CANCELLED:
            raise OrderAlreadyCancelledError(f"订单 {order_id} 已退票，无法重复取消")
        
        if order.status == OrderStatus.CHANGED:
            raise ChangeNotAllowedError(f"订单 {order_id} 已改签，无法退票")
        
        order.status = OrderStatus.CANCELLED
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def can_change_order(self, order_id):
        order = self.get_order_by_id(order_id)
        
        if order is None:
            raise OrderNotFoundError(f"订单 {order_id} 不存在")
        
        if order.status == OrderStatus.CANCELLED:
            return False, "订单已退票，无法改签"
        
        if order.status == OrderStatus.CHANGED:
            return False, "订单已改签，无法再次改签"
        
        return True, "可以改签"

    def calculate_price_difference(self, original_price, new_price):
        difference = new_price - original_price
        return {
            'original_price': original_price,
            'new_price': new_price,
            'difference': difference,
            'is_refund': difference < 0,
            'is_additional': difference > 0,
            'refund_amount': abs(difference) if difference < 0 else 0,
            'additional_amount': difference if difference > 0 else 0,
        }

    def change_order(
        self,
        original_order_id,
        new_train_number,
        new_departure_station,
        new_arrival_station,
        new_travel_date,
        new_departure_time,
        new_seat_number,
        new_seat_type,
        new_price,
    ):
        original_order = self.get_order_by_id(original_order_id)
        
        if original_order is None:
            raise OrderNotFoundError(f"订单 {original_order_id} 不存在")
        
        can_change, reason = self.can_change_order(original_order_id)
        if not can_change:
            raise ChangeNotAllowedError(reason)

        if self._has_existing_booking(
            original_order.id_number, 
            new_train_number, 
            new_travel_date,
            original_order_id
        ):
            raise DuplicateBookingError(
                f"乘客已购买 {new_train_number} 次列车 {new_travel_date} 的车票，无法改签"
            )

        price_info = self.calculate_price_difference(original_order.price, new_price)

        original_order.status = OrderStatus.CHANGED

        new_order = self.create_order(
            train_number=new_train_number,
            departure_station=new_departure_station,
            arrival_station=new_arrival_station,
            travel_date=new_travel_date,
            departure_time=new_departure_time,
            passenger_name=original_order.passenger_name,
            id_number=original_order.id_number,
            seat_number=new_seat_number,
            seat_type=new_seat_type,
            price=new_price,
            original_order_id=original_order_id,
        )

        return {
            'original_order': original_order,
            'new_order': new_order,
            'price_info': price_info,
        }

    def get_change_history(self, order_id):
        order = self.get_order_by_id(order_id)
        if order is None:
            return None
        
        history = []
        
        current = order
        while current:
            history.append({
                'order_id': current.order_id,
                'train_number': current.train_number,
                'seat_number': current.seat_number,
                'price': current.price,
                'status': current.status.value if hasattr(current.status, 'value') else current.status,
            })
            
            if current.original_order_id:
                current = self.get_order_by_id(current.original_order_id)
            else:
                current = None
        
        return list(reversed(history))

    def get_all_orders(self):
        return self.orders.copy()
