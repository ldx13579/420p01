import json
import os
from datetime import date, time, datetime
from enum import Enum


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
    def __init__(self, seat_number, seat_type, carriage, row, col, status=SeatStatus.AVAILABLE, locked_at=None):
        self.seat_number = seat_number
        self.seat_type = seat_type if isinstance(seat_type, SeatType) else SeatType.from_string(seat_type)
        self.carriage = carriage
        self.row = row
        self.col = col
        self.status = status if isinstance(status, SeatStatus) else SeatStatus.AVAILABLE
        self.locked_at = locked_at

    def to_dict(self):
        return {
            'seat_number': self.seat_number,
            'seat_type': self.seat_type.to_string(),
            'carriage': self.carriage,
            'row': self.row,
            'col': self.col,
            'status': self.status.value,
            'locked_at': self.locked_at.isoformat() if self.locked_at else None,
        }

    @classmethod
    def from_dict(cls, data):
        seat_type = SeatType.from_string(data['seat_type'])
        status = SeatStatus.AVAILABLE
        if data.get('status') == "已售":
            status = SeatStatus.OCCUPIED
        elif data.get('status') == "锁定":
            status = SeatStatus.LOCKED
        
        locked_at = None
        if data.get('locked_at'):
            try:
                locked_at = datetime.fromisoformat(data['locked_at'])
            except (ValueError, TypeError):
                pass
        
        return cls(
            seat_number=data['seat_number'],
            seat_type=seat_type,
            carriage=data['carriage'],
            row=data['row'],
            col=data['col'],
            status=status,
            locked_at=locked_at,
        )

    def is_lock_expired(self, lock_timeout_seconds=300):
        if self.status != SeatStatus.LOCKED or self.locked_at is None:
            return False
        elapsed = (datetime.now() - self.locked_at).total_seconds()
        return elapsed >= lock_timeout_seconds

    def __repr__(self):
        return f"Seat({self.seat_number}, {self.seat_type.value}, {self.status.value})"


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

    def get_seat_by_position(self, carriage, row, col):
        if carriage not in self.carriages:
            return None
        for seat in self.carriages[carriage]['seats']:
            if seat.row == row and seat.col == col:
                return seat
        return None

    def lock_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status == SeatStatus.AVAILABLE:
            seat.status = SeatStatus.LOCKED
            seat.locked_at = datetime.now()
            return True
        return False

    def unlock_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status == SeatStatus.LOCKED:
            seat.status = SeatStatus.AVAILABLE
            seat.locked_at = None
            return True
        return False

    def check_and_unlock_expired(self, lock_timeout_seconds=300):
        expired_count = 0
        for carriage_data in self.carriages.values():
            for seat in carriage_data['seats']:
                if seat.is_lock_expired(lock_timeout_seconds):
                    seat.status = SeatStatus.AVAILABLE
                    seat.locked_at = None
                    expired_count += 1
        return expired_count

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

    def get_carriage_by_type(self, seat_type):
        for carriage_num, carriage_data in self.carriages.items():
            if carriage_data['seat_type'] == seat_type:
                return carriage_num, carriage_data
        return None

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
            lines.append("    A  B  C    D  E  F")
            lines.append("   " + "-"*30)

            seat_letters = ['A', 'B', 'C', 'D', 'E', 'F']
            seats_per_row = carriage_data['seats_per_row']
            
            current_row = 1
            row_seats = {}
            
            for seat in carriage_data['seats']:
                if seat.row not in row_seats:
                    row_seats[seat.row] = {}
                row_seats[seat.row][seat.col] = seat

            for row in range(1, carriage_data['rows'] + 1):
                if row not in row_seats:
                    continue

                line_parts = [f"{row:2d} "]
                
                for col in range(1, 7):
                    if col > seats_per_row:
                        line_parts.append("   ")
                    elif col == 4:
                        line_parts.append("   ")
                        seat = row_seats[row].get(col)
                        if seat:
                            status_char = "○" if seat.status == SeatStatus.AVAILABLE else "●"
                            line_parts.append(f"{status_char}  ")
                        else:
                            line_parts.append("   ")
                    else:
                        seat = row_seats[row].get(col)
                        if seat:
                            status_char = "○" if seat.status == SeatStatus.AVAILABLE else "●"
                            line_parts.append(f"{status_char}  ")
                        else:
                            line_parts.append("   ")

                lines.append("".join(line_parts))

            lines.append("\n图例: ○=可用  ●=已售/锁定")

        return "\n".join(lines)


class SeatPricing:
    _DEFAULT_MULTIPLIERS = {
        SeatType.BUSINESS: 2.5,
        SeatType.FIRST: 1.5,
        SeatType.SECOND: 1.0,
    }
    
    _multipliers = _DEFAULT_MULTIPLIERS.copy()
    _data_file = None

    @classmethod
    def set_data_file(cls, filepath):
        cls._data_file = filepath

    @classmethod
    def get_multipliers(cls):
        return cls._multipliers.copy()

    @classmethod
    def save_to_file(cls, filepath=None):
        file_to_use = filepath or cls._data_file
        if not file_to_use:
            return False
        
        data = {
            'multipliers': {
                seat_type.value: multiplier
                for seat_type, multiplier in cls._multipliers.items()
            }
        }
        try:
            with open(file_to_use, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    @classmethod
    def load_from_file(cls, filepath=None):
        file_to_use = filepath or cls._data_file
        if not file_to_use:
            return False
        
        if not os.path.exists(file_to_use):
            return False
        
        try:
            with open(file_to_use, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'multipliers' in data:
                for seat_type_str, multiplier in data['multipliers'].items():
                    seat_type = SeatType.from_string(seat_type_str)
                    if isinstance(multiplier, (int, float)) and multiplier > 0:
                        cls._multipliers[seat_type] = multiplier
            return True
        except Exception:
            return False

    @classmethod
    def set_multipliers(cls, multipliers):
        if not isinstance(multipliers, dict):
            raise ValueError("价格乘数必须是字典类型")
        
        for seat_type, multiplier in multipliers.items():
            if isinstance(seat_type, str):
                seat_type = SeatType.from_string(seat_type)
            if not isinstance(seat_type, SeatType):
                raise ValueError(f"无效的座位类型: {seat_type}")
            if not isinstance(multiplier, (int, float)) or multiplier <= 0:
                raise ValueError(f"价格乘数必须是正数: {multiplier}")
        
        for seat_type, multiplier in multipliers.items():
            if isinstance(seat_type, str):
                seat_type = SeatType.from_string(seat_type)
            cls._multipliers[seat_type] = multiplier
        
        cls.save_to_file()
        return True

    @classmethod
    def set_multiplier(cls, seat_type, multiplier):
        if isinstance(seat_type, str):
            seat_type = SeatType.from_string(seat_type)
        if not isinstance(seat_type, SeatType):
            raise ValueError(f"无效的座位类型: {seat_type}")
        if not isinstance(multiplier, (int, float)) or multiplier <= 0:
            raise ValueError(f"价格乘数必须是正数: {multiplier}")
        
        cls._multipliers[seat_type] = multiplier
        cls.save_to_file()
        return True

    @classmethod
    def reset_to_default(cls):
        cls._multipliers = cls._DEFAULT_MULTIPLIERS.copy()
        cls.save_to_file()
        return True

    @classmethod
    def calculate_price(cls, base_price, seat_type):
        if isinstance(seat_type, str):
            seat_type = SeatType.from_string(seat_type)
        multiplier = cls._multipliers.get(seat_type, 1.0)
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

    def __repr__(self):
        return f"Train({self.train_number}, {self.departure_station}->{self.arrival_station})"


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

    def __repr__(self):
        return f"Order({self.order_id}, {self.train_number}, {self.status.value})"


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

    def __repr__(self):
        return f"WaitlistItem({self.waitlist_id}, {self.train_number}, {self.status.value})"
