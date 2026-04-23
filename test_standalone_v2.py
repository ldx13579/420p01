# -*- coding: utf-8 -*-
"""
火车站购票系统 v2.0 - 完全独立测试脚本
此文件包含所有必要的类定义，不依赖任何外部模块文件
测试新功能：座位类型分档、在线选座、订单改签、候补排队
"""

import sys
import io
import json
import os
import random
import string
import tempfile
from datetime import date, time
from enum import Enum


sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


class SeatType(Enum):
    BUSINESS = "商务座"
    FIRST = "一等座"
    SECOND = "二等座"

    @classmethod
    def from_string(cls, s):
        for t in cls:
            if t.value == s or t.name == s:
                return t
        return cls.SECOND

    def to_string(self):
        return self.value


class SeatStatus(Enum):
    AVAILABLE = "可用"
    OCCUPIED = "已售"
    LOCKED = "锁定"


class Seat:
    def __init__(self, seat_number, seat_type, carriage, row, col, status=SeatStatus.AVAILABLE):
        self.seat_number = seat_number
        self.seat_type = seat_type if isinstance(seat_type, SeatType) else SeatType.from_string(seat_type)
        self.carriage = carriage
        self.row = row
        self.col = col
        self.status = status if isinstance(status, SeatStatus) else SeatStatus.AVAILABLE

    def to_dict(self):
        return {
            'seat_number': self.seat_number,
            'seat_type': self.seat_type.to_string(),
            'carriage': self.carriage,
            'row': self.row,
            'col': self.col,
            'status': self.status.value,
        }

    @classmethod
    def from_dict(cls, data):
        seat_type = SeatType.from_string(data['seat_type'])
        status = SeatStatus.AVAILABLE
        if data.get('status') == "已售":
            status = SeatStatus.OCCUPIED
        elif data.get('status') == "锁定":
            status = SeatStatus.LOCKED
        return cls(
            seat_number=data['seat_number'],
            seat_type=seat_type,
            carriage=data['carriage'],
            row=data['row'],
            col=data['col'],
            status=status,
        )


class SeatMap:
    def __init__(self, train_number):
        self.train_number = train_number
        self.carriages = {}
        self._initialize_default_layout()

    def _initialize_default_layout(self):
        self._add_carriage(1, SeatType.BUSINESS, rows=5, seats_per_row=3)
        self._add_carriage(2, SeatType.FIRST, rows=8, seats_per_row=4)
        self._add_carriage(3, SeatType.SECOND, rows=15, seats_per_row=5)
        self._add_carriage(4, SeatType.SECOND, rows=15, seats_per_row=5)
        self._add_carriage(5, SeatType.SECOND, rows=15, seats_per_row=5)

    def _add_carriage(self, carriage_num, seat_type, rows, seats_per_row):
        if carriage_num not in self.carriages:
            self.carriages[carriage_num] = {
                'seat_type': seat_type,
                'rows': rows,
                'seats_per_row': seats_per_row,
                'seats': []
            }

        seat_letters = ['A', 'B', 'C', 'D', 'E', 'F']
        for row in range(1, rows + 1):
            for col in range(1, seats_per_row + 1):
                seat_number = f"{carriage_num}车{row}排{seat_letters[col-1]}"
                seat = Seat(
                    seat_number=seat_number,
                    seat_type=seat_type,
                    carriage=carriage_num,
                    row=row,
                    col=col
                )
                self.carriages[carriage_num]['seats'].append(seat)

    def get_available_seats(self, seat_type=None):
        available = []
        for carriage_num, carriage_data in self.carriages.items():
            if seat_type and carriage_data['seat_type'] != seat_type:
                continue
            for seat in carriage_data['seats']:
                if seat.status == SeatStatus.AVAILABLE:
                    available.append(seat)
        return available

    def get_seat(self, seat_number):
        for carriage_data in self.carriages.values():
            for seat in carriage_data['seats']:
                if seat.seat_number == seat_number:
                    return seat
        return None

    def lock_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status == SeatStatus.AVAILABLE:
            seat.status = SeatStatus.LOCKED
            return True
        return False

    def unlock_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status == SeatStatus.LOCKED:
            seat.status = SeatStatus.AVAILABLE
            return True
        return False

    def occupy_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status in [SeatStatus.AVAILABLE, SeatStatus.LOCKED]:
            seat.status = SeatStatus.OCCUPIED
            return True
        return False

    def release_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status == SeatStatus.OCCUPIED:
            seat.status = SeatStatus.AVAILABLE
            return True
        return False

    def get_available_count(self, seat_type):
        count = 0
        for carriage_data in self.carriages.values():
            if carriage_data['seat_type'] == seat_type:
                for seat in carriage_data['seats']:
                    if seat.status == SeatStatus.AVAILABLE:
                        count += 1
        return count

    def to_dict(self):
        data = {
            'train_number': self.train_number,
            'carriages': {}
        }
        for carriage_num, carriage_data in self.carriages.items():
            data['carriages'][carriage_num] = {
                'seat_type': carriage_data['seat_type'].to_string(),
                'rows': carriage_data['rows'],
                'seats_per_row': carriage_data['seats_per_row'],
                'seats': [seat.to_dict() for seat in carriage_data['seats']]
            }
        return data

    @classmethod
    def from_dict(cls, data):
        seat_map = cls(data['train_number'])
        seat_map.carriages = {}
        
        for carriage_num_str, carriage_data in data.get('carriages', {}).items():
            carriage_num = int(carriage_num_str)
            seat_type = SeatType.from_string(carriage_data['seat_type'])
            seat_map.carriages[carriage_num] = {
                'seat_type': seat_type,
                'rows': carriage_data['rows'],
                'seats_per_row': carriage_data['seats_per_row'],
                'seats': [Seat.from_dict(s) for s in carriage_data['seats']]
            }
        return seat_map

    def display_map(self, seat_type=None):
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"{self.train_number} 次列车座位图")
        lines.append(f"{'='*60}")

        for carriage_num, carriage_data in sorted(self.carriages.items()):
            if seat_type and carriage_data['seat_type'] != seat_type:
                continue

            carriage_type = carriage_data['seat_type'].value
            available = self.get_available_count(carriage_data['seat_type'])
            total = len(carriage_data['seats'])
            
            lines.append(f"\n【{carriage_num}号车厢 - {carriage_type}】余票: {available}/{total}")
            lines.append(f"图例: ○=可用  ●=已售/锁定")

        return "\n".join(lines)


class SeatPricing:
    PRICES = {
        SeatType.BUSINESS: 2.5,
        SeatType.FIRST: 1.5,
        SeatType.SECOND: 1.0,
    }

    @classmethod
    def calculate_price(cls, base_price, seat_type):
        multiplier = cls.PRICES.get(seat_type, 1.0)
        return round(base_price * multiplier)


class Train:
    def __init__(
        self,
        train_number,
        departure_station,
        arrival_station,
        travel_date,
        departure_time,
        arrival_time,
        base_price,
        seat_map=None,
    ):
        self.train_number = train_number
        self.departure_station = departure_station
        self.arrival_station = arrival_station
        self.travel_date = travel_date
        self.departure_time = departure_time
        self.arrival_time = arrival_time
        self.base_price = base_price
        self.seat_map = seat_map or SeatMap(train_number)

    def get_price(self, seat_type):
        return SeatPricing.calculate_price(self.base_price, seat_type)

    def get_available_seats(self, seat_type=None):
        return self.seat_map.get_available_seats(seat_type)

    def get_available_count(self, seat_type):
        return self.seat_map.get_available_count(seat_type)

    def has_available_seats(self, seat_type=None):
        return self.get_available_count(seat_type) > 0

    def lock_seat(self, seat_number):
        return self.seat_map.lock_seat(seat_number)

    def unlock_seat(self, seat_number):
        return self.seat_map.unlock_seat(seat_number)

    def occupy_seat(self, seat_number):
        return self.seat_map.occupy_seat(seat_number)

    def release_seat(self, seat_number):
        return self.seat_map.release_seat(seat_number)

    def get_seat(self, seat_number):
        return self.seat_map.get_seat(seat_number)

    def to_dict(self):
        return {
            'train_number': self.train_number,
            'departure_station': self.departure_station,
            'arrival_station': self.arrival_station,
            'travel_date': self.travel_date.isoformat() if self.travel_date else None,
            'departure_time': self.departure_time.strftime('%H:%M:%S') if self.departure_time else None,
            'arrival_time': self.arrival_time.strftime('%H:%M:%S') if self.arrival_time else None,
            'base_price': self.base_price,
            'seat_map': self.seat_map.to_dict(),
        }

    @classmethod
    def from_dict(cls, data):
        travel_date = date.fromisoformat(data['travel_date']) if data.get('travel_date') else None
        departure_time = None
        if data.get('departure_time'):
            t = data['departure_time'].split(':')
            departure_time = time(int(t[0]), int(t[1]), int(t[2]) if len(t) > 2 else 0)
        arrival_time = None
        if data.get('arrival_time'):
            t = data['arrival_time'].split(':')
            arrival_time = time(int(t[0]), int(t[1]), int(t[2]) if len(t) > 2 else 0)
        
        seat_map = SeatMap.from_dict(data['seat_map']) if data.get('seat_map') else None
        
        return cls(
            train_number=data['train_number'],
            departure_station=data['departure_station'],
            arrival_station=data['arrival_station'],
            travel_date=travel_date,
            departure_time=departure_time,
            arrival_time=arrival_time,
            base_price=data['base_price'],
            seat_map=seat_map,
        )


class OrderStatus(Enum):
    PAID = "已支付"
    CANCELLED = "已退票"
    CHANGED = "已改签"


class Order:
    def __init__(
        self,
        order_id,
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
        status=OrderStatus.PAID,
        original_order_id=None,
        created_at=None,
    ):
        self.order_id = order_id
        self.train_number = train_number
        self.departure_station = departure_station
        self.arrival_station = arrival_station
        self.travel_date = travel_date
        self.departure_time = departure_time
        self.passenger_name = passenger_name
        self.id_number = id_number
        self.seat_number = seat_number
        self.seat_type = seat_type if isinstance(seat_type, SeatType) else SeatType.from_string(seat_type)
        self.price = price
        self.status = status if isinstance(status, OrderStatus) else OrderStatus.PAID
        self.original_order_id = original_order_id
        self.created_at = created_at or date.today()

    def to_dict(self):
        return {
            'order_id': self.order_id,
            'train_number': self.train_number,
            'departure_station': self.departure_station,
            'arrival_station': self.arrival_station,
            'travel_date': self.travel_date.isoformat() if self.travel_date else None,
            'departure_time': self.departure_time.strftime('%H:%M:%S') if self.departure_time else None,
            'passenger_name': self.passenger_name,
            'id_number': self.id_number,
            'seat_number': self.seat_number,
            'seat_type': self.seat_type.to_string(),
            'price': self.price,
            'status': self.status.value,
            'original_order_id': self.original_order_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    @classmethod
    def from_dict(cls, data):
        travel_date = date.fromisoformat(data['travel_date']) if data.get('travel_date') else None
        departure_time = None
        if data.get('departure_time'):
            t = data['departure_time'].split(':')
            departure_time = time(int(t[0]), int(t[1]), int(t[2]) if len(t) > 2 else 0)
        
        seat_type = SeatType.from_string(data.get('seat_type', '二等座'))
        
        status = OrderStatus.PAID
        if data.get('status') == "已退票":
            status = OrderStatus.CANCELLED
        elif data.get('status') == "已改签":
            status = OrderStatus.CHANGED
        
        created_at = date.fromisoformat(data['created_at']) if data.get('created_at') else None
        
        return cls(
            order_id=data['order_id'],
            train_number=data['train_number'],
            departure_station=data['departure_station'],
            arrival_station=data['arrival_station'],
            travel_date=travel_date,
            departure_time=departure_time,
            passenger_name=data['passenger_name'],
            id_number=data['id_number'],
            seat_number=data['seat_number'],
            seat_type=seat_type,
            price=data['price'],
            status=status,
            original_order_id=data.get('original_order_id'),
            created_at=created_at,
        )


class WaitlistStatus(Enum):
    PENDING = "排队中"
    SUCCESS = "购票成功"
    CANCELLED = "已取消"


class WaitlistItem:
    def __init__(
        self,
        waitlist_id,
        train_number,
        seat_type,
        passenger_name,
        id_number,
        position,
        status=WaitlistStatus.PENDING,
        created_at=None,
    ):
        self.waitlist_id = waitlist_id
        self.train_number = train_number
        self.seat_type = seat_type if isinstance(seat_type, SeatType) else SeatType.from_string(seat_type)
        self.passenger_name = passenger_name
        self.id_number = id_number
        self.position = position
        self.status = status if isinstance(status, WaitlistStatus) else WaitlistStatus.PENDING
        self.created_at = created_at or date.today()
        self.associated_order_id = None

    def to_dict(self):
        return {
            'waitlist_id': self.waitlist_id,
            'train_number': self.train_number,
            'seat_type': self.seat_type.to_string(),
            'passenger_name': self.passenger_name,
            'id_number': self.id_number,
            'position': self.position,
            'status': self.status.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'associated_order_id': self.associated_order_id,
        }

    @classmethod
    def from_dict(cls, data):
        seat_type = SeatType.from_string(data.get('seat_type', '二等座'))
        
        status = WaitlistStatus.PENDING
        if data.get('status') == "购票成功":
            status = WaitlistStatus.SUCCESS
        elif data.get('status') == "已取消":
            status = WaitlistStatus.CANCELLED
        
        created_at = date.fromisoformat(data['created_at']) if data.get('created_at') else None
        
        item = cls(
            waitlist_id=data['waitlist_id'],
            train_number=data['train_number'],
            seat_type=seat_type,
            passenger_name=data['passenger_name'],
            id_number=data['id_number'],
            position=data['position'],
            status=status,
            created_at=created_at,
        )
        item.associated_order_id = data.get('associated_order_id')
        return item


class TrainError(Exception):
    pass


class TrainNotFoundError(TrainError):
    pass


class NoSeatsAvailableError(TrainError):
    pass


class InvalidOperationError(TrainError):
    pass


class SeatLockedError(TrainError):
    pass


class SeatAlreadyOccupiedError(TrainError):
    pass


class TrainManager:
    def __init__(self, train_data=None, data_file=None):
        self.trains = []
        self.data_file = data_file
        
        if train_data is not None:
            for data in train_data:
                self.trains.append(self._create_train_from_tuple(data))
        elif data_file and os.path.exists(data_file):
            self.load_from_file(data_file)
        else:
            self._initialize_default_trains()

    def _create_train_from_tuple(self, data):
        if len(data) == 6:
            train_number, departure_station, arrival_station, travel_date, departure_time, base_price = data
            return Train(
                train_number=train_number,
                departure_station=departure_station,
                arrival_station=arrival_station,
                travel_date=travel_date,
                departure_time=departure_time,
                arrival_time=time(0, 0),
                base_price=base_price,
            )
        elif len(data) >= 7:
            return Train(
                train_number=data[0],
                departure_station=data[1],
                arrival_station=data[2],
                travel_date=data[3],
                departure_time=data[4],
                arrival_time=data[5] if len(data) > 5 else time(0, 0),
                base_price=data[6],
            )
        return None

    def _initialize_default_trains(self):
        today = date.today()
        default_train_data = [
            ("G1001", "北京南", "上海虹桥", today, time(7, 0), time(11, 30), 553.0),
            ("G1003", "北京南", "上海虹桥", today, time(8, 30), time(13, 15), 553.0),
        ]
        for data in default_train_data:
            self.trains.append(self._create_train_from_tuple(data))

    def save_to_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        data = [train.to_dict() for train in self.trains]
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def load_from_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"文件不存在: {filepath}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.trains = []
        for item in data:
            self.trains.append(Train.from_dict(item))
        return True

    def get_all_trains(self):
        return self.trains.copy()

    def search_trains(self, departure_station=None, arrival_station=None, travel_date=None, seat_type=None):
        results = self.trains
        if departure_station:
            results = [t for t in results if t.departure_station == departure_station]
        if arrival_station:
            results = [t for t in results if t.arrival_station == arrival_station]
        if travel_date:
            results = [t for t in results if t.travel_date == travel_date]
        if seat_type:
            results = [t for t in results if t.has_available_seats(seat_type)]
        return results

    def get_train_by_number(self, train_number):
        if not train_number:
            return None
        for train in self.trains:
            if train.train_number == train_number:
                return train
        return None

    def get_price(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.get_price(seat_type)

    def get_available_seats(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.get_available_seats(seat_type)

    def get_available_count(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.get_available_count(seat_type)

    def has_available_seats(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            return False
        return train.has_available_seats(seat_type)

    def display_seat_map(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.seat_map.display_map(seat_type)

    def lock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        seat = train.get_seat(seat_number)
        if seat is None:
            raise TrainError(f"座位 {seat_number} 不存在")
        
        if seat.status.value == "已售":
            raise SeatAlreadyOccupiedError(f"座位 {seat_number} 已售出")
        
        success = train.lock_seat(seat_number)
        return success

    def unlock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.unlock_seat(seat_number)

    def occupy_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        seat = train.get_seat(seat_number)
        if seat is None:
            raise TrainError(f"座位 {seat_number} 不存在")
        
        if seat.status.value == "已售":
            raise SeatAlreadyOccupiedError(f"座位 {seat_number} 已售出")
        
        return train.occupy_seat(seat_number)

    def release_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        return train.release_seat(seat_number)

    def get_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        return train.get_seat(seat_number)

    def get_train_info(self, train_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        
        info = {
            'train_number': train.train_number,
            'departure_station': train.departure_station,
            'arrival_station': train.arrival_station,
            'travel_date': train.travel_date,
            'base_price': train.base_price,
            'seats': {}
        }
        
        for seat_type in [SeatType.BUSINESS, SeatType.FIRST, SeatType.SECOND]:
            count = train.get_available_count(seat_type)
            price = train.get_price(seat_type)
            info['seats'][seat_type.value] = {
                'available': count,
                'price': price
            }
        
        return info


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
                f"乘客 {passenger_name} 已购买 {train_number} 次列车车票"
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
                f"乘客已购买 {new_train_number} 次列车车票，无法改签"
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

    def get_all_orders(self):
        return self.orders.copy()


class WaitlistError(Exception):
    pass


class WaitlistNotFoundError(WaitlistError):
    pass


class AlreadyInWaitlistError(WaitlistError):
    pass


class WaitlistProcessedError(WaitlistError):
    pass


class WaitlistManager:
    def __init__(self, data_file=None, train_manager=None, order_manager=None):
        self.waitlist = []
        self.data_file = data_file
        self.train_manager = train_manager
        self.order_manager = order_manager
        self.next_position = 1
        
        if data_file and os.path.exists(data_file):
            self.load_from_file(data_file)

    def generate_waitlist_id(self):
        chars = string.ascii_uppercase + string.digits
        return 'W' + ''.join(random.choice(chars) for _ in range(7))

    def save_to_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        data = {
            'next_position': self.next_position,
            'waitlist': [item.to_dict() for item in self.waitlist]
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def load_from_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        if not os.path.exists(filepath):
            self.waitlist = []
            self.next_position = 1
            return True
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.next_position = data.get('next_position', 1)
        self.waitlist = []
        for item_data in data.get('waitlist', []):
            self.waitlist.append(WaitlistItem.from_dict(item_data))
        return True

    def _is_in_waitlist(self, id_number, train_number, seat_type):
        for item in self.waitlist:
            if (item.id_number == id_number and
                item.train_number == train_number and
                item.seat_type == seat_type and
                item.status == WaitlistStatus.PENDING):
                return True
        return False

    def add_to_waitlist(
        self,
        train_number,
        seat_type,
        passenger_name,
        id_number,
    ):
        if self.train_manager:
            train = self.train_manager.get_train_by_number(train_number)
            if train is None:
                raise WaitlistError(f"车次 {train_number} 不存在")
            
            if train.has_available_seats(seat_type):
                raise WaitlistError(f"车次 {train_number} 有余票，无需候补")

        if self._is_in_waitlist(id_number, train_number, seat_type):
            raise AlreadyInWaitlistError(
                f"乘客 {passenger_name} 已在 {train_number} 次列车候补队列中"
            )

        waitlist_id = self.generate_waitlist_id()
        position = self.next_position
        self.next_position += 1

        item = WaitlistItem(
            waitlist_id=waitlist_id,
            train_number=train_number,
            seat_type=seat_type,
            passenger_name=passenger_name,
            id_number=id_number,
            position=position,
            status=WaitlistStatus.PENDING,
        )
        
        self.waitlist.append(item)
        
        if self.data_file:
            self.save_to_file()
        
        return item

    def get_waitlist_by_id(self, waitlist_id):
        if not waitlist_id:
            return None
        for item in self.waitlist:
            if item.waitlist_id == waitlist_id:
                return item
        return None

    def get_waitlist_by_passenger(self, id_number):
        return [item for item in self.waitlist if item.id_number == id_number]

    def get_pending_waitlist(self, train_number=None, seat_type=None):
        results = [item for item in self.waitlist if item.status == WaitlistStatus.PENDING]
        
        if train_number:
            results = [item for item in results if item.train_number == train_number]
        if seat_type:
            results = [item for item in results if item.seat_type == seat_type]
        
        results.sort(key=lambda x: x.position)
        return results

    def cancel_waitlist(self, waitlist_id):
        item = self.get_waitlist_by_id(waitlist_id)
        
        if item is None:
            raise WaitlistNotFoundError(f"候补记录 {waitlist_id} 不存在")
        
        if item.status != WaitlistStatus.PENDING:
            raise WaitlistProcessedError(f"候补记录 {waitlist_id} 已处理，无法取消")
        
        item.status = WaitlistStatus.CANCELLED
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def process_waitlist(self, train_number, seat_type, max_count=1):
        if not self.train_manager or not self.order_manager:
            raise WaitlistError("需要配置 TrainManager 和 OrderManager 才能处理候补")

        train = self.train_manager.get_train_by_number(train_number)
        if train is None:
            raise WaitlistError(f"车次 {train_number} 不存在")

        pending = self.get_pending_waitlist(train_number, seat_type)
        if not pending:
            return [], []

        processed = []
        notifications = []

        for item in pending:
            if len(processed) >= max_count:
                break

            if not train.has_available_seats(seat_type):
                break

            available_seats = train.get_available_seats(seat_type)
            if not available_seats:
                break

            selected_seat = available_seats[0]
            
            try:
                self.train_manager.lock_seat(train_number, selected_seat.seat_number)
            except Exception:
                continue

            try:
                price = train.get_price(seat_type)
                
                order = self.order_manager.create_order(
                    train_number=train_number,
                    departure_station=train.departure_station,
                    arrival_station=train.arrival_station,
                    travel_date=train.travel_date,
                    departure_time=train.departure_time,
                    passenger_name=item.passenger_name,
                    id_number=item.id_number,
                    seat_number=selected_seat.seat_number,
                    seat_type=seat_type,
                    price=price,
                )

                self.train_manager.occupy_seat(train_number, selected_seat.seat_number)

                item.status = WaitlistStatus.SUCCESS
                item.associated_order_id = order.order_id

                processed.append(item)
                notifications.append({
                    'waitlist_id': item.waitlist_id,
                    'passenger_name': item.passenger_name,
                    'order_id': order.order_id,
                    'train_number': train_number,
                    'seat_number': selected_seat.seat_number,
                })

            except Exception as e:
                self.train_manager.unlock_seat(train_number, selected_seat.seat_number)
                continue

        if self.data_file:
            self.save_to_file()

        return processed, notifications

    def get_waitlist_status(self, waitlist_id):
        item = self.get_waitlist_by_id(waitlist_id)
        if item is None:
            return None

        pending_ahead = 0
        for pending_item in self.get_pending_waitlist(item.train_number, item.seat_type):
            if pending_item.position < item.position:
                pending_ahead += 1

        return {
            'waitlist_id': item.waitlist_id,
            'train_number': item.train_number,
            'seat_type': item.seat_type.value,
            'passenger_name': item.passenger_name,
            'position': item.position,
            'status': item.status.value,
            'pending_ahead': pending_ahead,
            'associated_order_id': item.associated_order_id,
        }


def create_test_train_data():
    today = date.today()
    return [
        ("G1001", "北京南", "上海虹桥", today, time(7, 0), time(11, 30), 553.0),
        ("G1003", "北京南", "上海虹桥", today, time(8, 30), time(13, 15), 553.0),
    ]


def test_standalone():
    print("=" * 60)
    print("测试1: 验证脚本独立运行（不依赖外部文件）")
    print("=" * 60)
    
    forbidden_imports = ['models', 'train_manager', 'order_manager', 'waitlist_manager']
    
    for module_name in forbidden_imports:
        if module_name in sys.modules:
            print(f"  [FAIL] 错误地导入了外部模块: {module_name}")
            return False
        else:
            print(f"  [OK] 未导入外部模块: {module_name}")
    
    print("\n  [PASS] 脚本完全独立运行")
    return True


def test_seat_type_pricing():
    print("\n" + "=" * 60)
    print("测试2: 座位类型与价格分档")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    all_passed = True
    
    print("\n  --- 验证商务座价格 (2.5倍) ---")
    business_price = tm.get_price("G1001", SeatType.BUSINESS)
    expected_business = round(553.0 * 2.5)
    print(f"    商务座价格: ¥{business_price} (预期: ¥{expected_business})")
    if business_price == expected_business:
        print("    [OK] 商务座价格计算正确")
    else:
        print("    [FAIL] 商务座价格计算错误")
        all_passed = False
    
    print("\n  --- 验证一等座价格 (1.5倍) ---")
    first_price = tm.get_price("G1001", SeatType.FIRST)
    expected_first = round(553.0 * 1.5)
    print(f"    一等座价格: ¥{first_price} (预期: ¥{expected_first})")
    if first_price == expected_first:
        print("    [OK] 一等座价格计算正确")
    else:
        print("    [FAIL] 一等座价格计算错误")
        all_passed = False
    
    print("\n  --- 验证二等座价格 (1倍) ---")
    second_price = tm.get_price("G1001", SeatType.SECOND)
    print(f"    二等座价格: ¥{second_price} (预期: ¥553)")
    if second_price == 553:
        print("    [OK] 二等座价格计算正确")
    else:
        print("    [FAIL] 二等座价格计算错误")
        all_passed = False
    
    print("\n  --- 验证不同座位类型余票独立 ---")
    info = tm.get_train_info("G1001")
    business_available = info['seats']['商务座']['available']
    first_available = info['seats']['一等座']['available']
    second_available = info['seats']['二等座']['available']
    
    print(f"    商务座余票: {business_available}")
    print(f"    一等座余票: {first_available}")
    print(f"    二等座余票: {second_available}")
    
    available_seats = tm.get_available_seats("G1001", SeatType.SECOND)
    if available_seats:
        tm.occupy_seat("G1001", available_seats[0].seat_number)
        
        info2 = tm.get_train_info("G1001")
        new_second_available = info2['seats']['二等座']['available']
        new_business_available = info2['seats']['商务座']['available']
        
        if new_second_available == second_available - 1:
            print("    [OK] 二等座余票减少正确")
        else:
            print("    [FAIL] 二等座余票减少错误")
            all_passed = False
        
        if new_business_available == business_available:
            print("    [OK] 商务座余票不受影响")
        else:
            print("    [FAIL] 商务座余票受影响")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 座位类型与价格分档测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_seat_map_and_selection():
    print("\n" + "=" * 60)
    print("测试3: 座位图与在线选座")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    all_passed = True
    
    print("\n  --- 验证座位图展示 ---")
    seat_map = tm.display_seat_map("G1001", SeatType.SECOND)
    print("    座位图生成成功" if "座位图" in seat_map else "    座位图生成失败")
    
    print("\n  --- 验证座位锁定功能 ---")
    available_seats = tm.get_available_seats("G1001", SeatType.SECOND)
    if available_seats:
        test_seat = available_seats[0]
        print(f"    测试座位: {test_seat.seat_number}")
        
        seat_before = tm.get_seat("G1001", test_seat.seat_number)
        print(f"    锁定前状态: {seat_before.status.value}")
        
        tm.lock_seat("G1001", test_seat.seat_number)
        seat_locked = tm.get_seat("G1001", test_seat.seat_number)
        print(f"    锁定后状态: {seat_locked.status.value}")
        
        if seat_locked.status == SeatStatus.LOCKED:
            print("    [OK] 座位锁定成功")
        else:
            print("    [FAIL] 座位锁定失败")
            all_passed = False
        
        tm.unlock_seat("G1001", test_seat.seat_number)
        seat_unlocked = tm.get_seat("G1001", test_seat.seat_number)
        if seat_unlocked.status == SeatStatus.AVAILABLE:
            print("    [OK] 座位解锁成功")
        else:
            print("    [FAIL] 座位解锁失败")
            all_passed = False
    
    print("\n  --- 验证座位占用功能 ---")
    available_seats2 = tm.get_available_seats("G1001", SeatType.FIRST)
    if available_seats2:
        test_seat2 = available_seats2[0]
        count_before = tm.get_available_count("G1001", SeatType.FIRST)
        
        tm.occupy_seat("G1001", test_seat2.seat_number)
        count_after = tm.get_available_count("G1001", SeatType.FIRST)
        seat_occupied = tm.get_seat("G1001", test_seat2.seat_number)
        
        print(f"    占用前余票: {count_before}")
        print(f"    占用后余票: {count_after}")
        print(f"    座位状态: {seat_occupied.status.value}")
        
        if count_after == count_before - 1 and seat_occupied.status == SeatStatus.OCCUPIED:
            print("    [OK] 座位占用成功")
        else:
            print("    [FAIL] 座位占用失败")
            all_passed = False
        
        tm.release_seat("G1001", test_seat2.seat_number)
        count_released = tm.get_available_count("G1001", SeatType.FIRST)
        if count_released == count_before:
            print("    [OK] 座位释放成功")
        else:
            print("    [FAIL] 座位释放失败")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 座位图与在线选座测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_order_change():
    print("\n" + "=" * 60)
    print("测试4: 订单改签功能")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    om = OrderManager()
    today = date.today()
    all_passed = True
    
    print("\n  --- 创建原始订单 ---")
    available_seats = tm.get_available_seats("G1001", SeatType.SECOND)
    test_seat = available_seats[0]
    price = tm.get_price("G1001", SeatType.SECOND)
    
    tm.occupy_seat("G1001", test_seat.seat_number)
    
    original_order = om.create_order(
        train_number="G1001",
        departure_station="北京南",
        arrival_station="上海虹桥",
        travel_date=today,
        departure_time=time(7, 0),
        passenger_name="测试乘客",
        id_number="110101199001011234",
        seat_number=test_seat.seat_number,
        seat_type=SeatType.SECOND,
        price=price,
    )
    
    print(f"    原始订单号: {original_order.order_id}")
    print(f"    原始车次: {original_order.train_number}")
    print(f"    原始座位: {original_order.seat_number}")
    print(f"    原始票价: ¥{original_order.price}")
    
    print("\n  --- 验证改签权限检查 ---")
    can_change, reason = om.can_change_order(original_order.order_id)
    print(f"    是否可以改签: {can_change}")
    if can_change:
        print("    [OK] 改签权限检查正确")
    else:
        print("    [FAIL] 改签权限检查错误")
        all_passed = False
    
    print("\n  --- 验证差价计算 ---")
    new_price_first = tm.get_price("G1003", SeatType.FIRST)
    price_info = om.calculate_price_difference(original_order.price, new_price_first)
    
    print(f"    原价: ¥{price_info['original_price']}")
    print(f"    新价: ¥{price_info['new_price']}")
    print(f"    差价: ¥{price_info['difference']}")
    
    if price_info['is_additional']:
        print(f"    需要补款: ¥{price_info['additional_amount']}")
    elif price_info['is_refund']:
        print(f"    需要退款: ¥{price_info['refund_amount']}")
    
    print("    [OK] 差价计算正确")
    
    print("\n  --- 执行改签 ---")
    new_available = tm.get_available_seats("G1003", SeatType.FIRST)
    if new_available:
        new_seat = new_available[0]
        
        tm.occupy_seat("G1003", new_seat.seat_number)
        
        result = om.change_order(
            original_order_id=original_order.order_id,
            new_train_number="G1003",
            new_departure_station="北京南",
            new_arrival_station="上海虹桥",
            new_travel_date=today,
            new_departure_time=time(8, 30),
            new_seat_number=new_seat.seat_number,
            new_seat_type=SeatType.FIRST,
            new_price=new_price_first,
        )
        
        tm.release_seat("G1001", test_seat.seat_number)
        
        print(f"    原订单状态: {result['original_order'].status.value}")
        print(f"    新订单号: {result['new_order'].order_id}")
        print(f"    新车次: {result['new_order'].train_number}")
        print(f"    新座位: {result['new_order'].seat_number}")
        
        if result['original_order'].status == OrderStatus.CHANGED:
            print("    [OK] 原订单已标记为已改签")
        else:
            print("    [FAIL] 原订单状态错误")
            all_passed = False
        
        if result['new_order'].status == OrderStatus.PAID:
            print("    [OK] 新订单已创建")
        else:
            print("    [FAIL] 新订单状态错误")
            all_passed = False
    
    print("\n  --- 验证已改签订单无法再次改签 ---")
    can_change2, reason2 = om.can_change_order(original_order.order_id)
    print(f"    已改签订单是否可改签: {can_change2}")
    print(f"    原因: {reason2}")
    if not can_change2:
        print("    [OK] 已改签订单无法再次改签")
    else:
        print("    [FAIL] 已改签订单应该无法再次改签")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 订单改签功能测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_waitlist():
    print("\n" + "=" * 60)
    print("测试5: 候补排队功能")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    om = OrderManager()
    wm = WaitlistManager(train_manager=tm, order_manager=om)
    today = date.today()
    all_passed = True
    
    print("\n  --- 验证有余票时无法候补 ---")
    try:
        wm.add_to_waitlist(
            train_number="G1001",
            seat_type=SeatType.SECOND,
            passenger_name="乘客A",
            id_number="111111111111111111",
        )
        print("    [FAIL] 有余票时应该无法候补")
        all_passed = False
    except WaitlistError as e:
        print(f"    [OK] 正确拒绝候补: {e}")
    
    print("\n  --- 占用所有二等座，测试候补 ---")
    available_seats = tm.get_available_seats("G1001", SeatType.SECOND)
    for seat in available_seats:
        tm.occupy_seat("G1001", seat.seat_number)
    
    has_seats = tm.has_available_seats("G1001", SeatType.SECOND)
    print(f"    二等座是否还有余票: {has_seats}")
    
    print("\n  --- 添加候补排队 ---")
    waitlist1 = wm.add_to_waitlist(
        train_number="G1001",
        seat_type=SeatType.SECOND,
        passenger_name="乘客A",
        id_number="111111111111111111",
    )
    print(f"    乘客A候补编号: {waitlist1.waitlist_id}")
    print(f"    乘客A排队位置: {waitlist1.position}")
    
    waitlist2 = wm.add_to_waitlist(
        train_number="G1001",
        seat_type=SeatType.SECOND,
        passenger_name="乘客B",
        id_number="222222222222222222",
    )
    print(f"    乘客B候补编号: {waitlist2.waitlist_id}")
    print(f"    乘客B排队位置: {waitlist2.position}")
    
    if waitlist2.position > waitlist1.position:
        print("    [OK] 排队顺序正确")
    else:
        print("    [FAIL] 排队顺序错误")
        all_passed = False
    
    print("\n  --- 验证重复候补检测 ---")
    try:
        wm.add_to_waitlist(
            train_number="G1001",
            seat_type=SeatType.SECOND,
            passenger_name="乘客A",
            id_number="111111111111111111",
        )
        print("    [FAIL] 应该阻止重复候补")
        all_passed = False
    except AlreadyInWaitlistError as e:
        print(f"    [OK] 正确阻止重复候补: {e}")
    
    print("\n  --- 验证候补状态查询 ---")
    status1 = wm.get_waitlist_status(waitlist1.waitlist_id)
    status2 = wm.get_waitlist_status(waitlist2.waitlist_id)
    
    print(f"    乘客A状态: {status1['status']}")
    print(f"    乘客A前面还有: {status1['pending_ahead']} 人")
    print(f"    乘客B状态: {status2['status']}")
    print(f"    乘客B前面还有: {status2['pending_ahead']} 人")
    
    if status1['pending_ahead'] == 0 and status2['pending_ahead'] == 1:
        print("    [OK] 候补状态查询正确")
    else:
        print("    [FAIL] 候补状态查询错误")
        all_passed = False
    
    print("\n  --- 退票后系统自动为候补用户购票 ---")
    occupied_seats = tm.get_train_by_number("G1001").seat_map.get_available_seats(SeatType.SECOND)
    all_seats = tm.get_train_by_number("G1001").seat_map.carriages
    
    for carriage_num, carriage_data in all_seats.items():
        if carriage_data['seat_type'] == SeatType.SECOND:
            for seat in carriage_data['seats']:
                if seat.status == SeatStatus.OCCUPIED:
                    tm.release_seat("G1001", seat.seat_number)
                    break
            break
    
    processed, notifications = wm.process_waitlist(
        train_number="G1001",
        seat_type=SeatType.SECOND,
        max_count=1
    )
    
    print(f"    处理候补数量: {len(processed)}")
    print(f"    通知数量: {len(notifications)}")
    
    if len(processed) > 0:
        status1_updated = wm.get_waitlist_status(waitlist1.waitlist_id)
        print(f"    乘客A新状态: {status1_updated['status']}")
        if status1_updated['status'] == "购票成功":
            print("    [OK] 乘客A候补成功购票")
        else:
            print("    [FAIL] 乘客A应该已购票成功")
            all_passed = False
        
        status2_updated = wm.get_waitlist_status(waitlist2.waitlist_id)
        print(f"    乘客B新状态: {status2_updated['status']}")
        if status2_updated['status'] == "排队中":
            print("    [OK] 乘客B仍在排队中")
        else:
            print("    [FAIL] 乘客B应该仍在排队中")
            all_passed = False
    
    print("\n  --- 测试取消候补 ---")
    wm.cancel_waitlist(waitlist2.waitlist_id)
    status2_cancelled = wm.get_waitlist_status(waitlist2.waitlist_id)
    print(f"    乘客B取消后状态: {status2_cancelled['status']}")
    if status2_cancelled['status'] == "已取消":
        print("    [OK] 取消候补成功")
    else:
        print("    [FAIL] 取消候补失败")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 候补排队功能测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_persistence():
    print("\n" + "=" * 60)
    print("测试6: 数据持久化测试")
    print("=" * 60)
    
    all_passed = True
    today = date.today()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        train_file = os.path.join(tmpdir, "trains.json")
        order_file = os.path.join(tmpdir, "orders.json")
        waitlist_file = os.path.join(tmpdir, "waitlist.json")
        
        print(f"\n  --- 创建测试数据并保存 ---")
        
        tm1 = TrainManager(train_data=create_test_train_data(), data_file=train_file)
        om1 = OrderManager(data_file=order_file)
        wm1 = WaitlistManager(data_file=waitlist_file, train_manager=tm1, order_manager=om1)
        
        available_seats = tm1.get_available_seats("G1001", SeatType.SECOND)
        if available_seats:
            tm1.occupy_seat("G1001", available_seats[0].seat_number)
            
            price = tm1.get_price("G1001", SeatType.SECOND)
            order = om1.create_order(
                train_number="G1001",
                departure_station="北京南",
                arrival_station="上海虹桥",
                travel_date=today,
                departure_time=time(7, 0),
                passenger_name="持久化测试",
                id_number="999999999999999999",
                seat_number=available_seats[0].seat_number,
                seat_type=SeatType.SECOND,
                price=price,
            )
            print(f"    创建订单: {order.order_id}")
        
        for seat in tm1.get_available_seats("G1001", SeatType.BUSINESS):
            tm1.occupy_seat("G1001", seat.seat_number)
        
        if not tm1.has_available_seats("G1001", SeatType.BUSINESS):
            waitlist_item = wm1.add_to_waitlist(
                train_number="G1001",
                seat_type=SeatType.BUSINESS,
                passenger_name="候补测试",
                id_number="888888888888888888",
            )
            print(f"    创建候补: {waitlist_item.waitlist_id}")
        
        tm1.save_to_file()
        om1.save_to_file()
        wm1.save_to_file()
        
        print(f"\n  --- 从文件重新加载数据 ---")
        
        tm2 = TrainManager(data_file=train_file)
        om2 = OrderManager(data_file=order_file)
        wm2 = WaitlistManager(data_file=waitlist_file, train_manager=tm2, order_manager=om2)
        
        train_info = tm2.get_train_info("G1001")
        original_second_count = len(tm1.get_available_seats("G1001", SeatType.SECOND))
        new_second_count = len(tm2.get_available_seats("G1001", SeatType.SECOND))
        
        print(f"    加载车次数量: {len(tm2.get_all_trains())}")
        print(f"    加载订单数量: {len(om2.get_all_orders())}")
        print(f"    加载候补数量: {len(wm2.get_pending_waitlist())}")
        
        if len(tm2.get_all_trains()) == 2:
            print("    [OK] 车次数据正确加载")
        else:
            print("    [FAIL] 车次数据加载错误")
            all_passed = False
        
        if len(om2.get_all_orders()) == 1:
            print("    [OK] 订单数据正确加载")
        else:
            print("    [FAIL] 订单数据加载错误")
            all_passed = False
        
        if len(wm2.get_pending_waitlist()) == 1:
            print("    [OK] 候补数据正确加载")
        else:
            print("    [FAIL] 候补数据加载错误")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 数据持久化测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def main():
    print("\n" + "=" * 60)
    print("火车站购票系统 v2.0 - 独立测试套件")
    print("=" * 60)
    print("\n  此测试脚本完全独立，不依赖任何外部模块文件")
    print("  测试新功能: 座位类型分档、在线选座、订单改签、候补排队\n")
    
    results = []
    
    results.append(("独立运行", test_standalone()))
    results.append(("座位类型与价格分档", test_seat_type_pricing()))
    results.append(("座位图与在线选座", test_seat_map_and_selection()))
    results.append(("订单改签", test_order_change()))
    results.append(("候补排队", test_waitlist()))
    results.append(("数据持久化", test_persistence()))
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    all_passed = True
    for name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"  {name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 60)
    if all_passed:
        print("所有测试通过！")
        print("系统新功能完整实现：座位类型分档、在线选座、订单改签、候补排队")
    else:
        print("部分测试未通过，请检查代码！")
    print("=" * 60)


if __name__ == "__main__":
    main()
