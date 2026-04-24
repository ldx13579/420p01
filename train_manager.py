import json
import os
from datetime import date, time
from models import Train, SeatType, SeatPricing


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
        tomorrow = date(today.year, today.month, today.day + 1)
        day_after = date(today.year, today.month, today.day + 2)

        default_train_data = [
            ("G1001", "北京南", "上海虹桥", today, time(7, 0), time(11, 30), 553.0),
            ("G1003", "北京南", "上海虹桥", today, time(8, 30), time(13, 15), 553.0),
            ("G1005", "北京南", "上海虹桥", tomorrow, time(9, 0), time(13, 45), 553.0),
            ("G2001", "上海虹桥", "杭州东", today, time(10, 0), time(11, 15), 73.0),
            ("G2003", "上海虹桥", "杭州东", tomorrow, time(14, 30), time(15, 45), 73.0),
            ("G3001", "广州南", "深圳北", today, time(11, 0), time(11, 30), 74.5),
            ("G3003", "广州南", "深圳北", tomorrow, time(16, 0), time(16, 30), 74.5),
            ("G4001", "成都东", "重庆西", today, time(12, 0), time(13, 30), 96.5),
            ("G4003", "成都东", "重庆西", day_after, time(18, 0), time(19, 30), 96.5),
            ("G5001", "西安北", "郑州东", today, time(13, 0), time(15, 30), 239.0),
            ("G5003", "西安北", "郑州东", tomorrow, time(20, 0), time(22, 30), 239.0),
            ("G6001", "武汉", "长沙南", today, time(14, 0), time(16, 15), 164.5),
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
        
        self.check_and_unlock_expired(train_number)
        
        return train.get_available_seats(seat_type)

    def get_available_count(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.get_available_count(seat_type)

    def has_available_seats(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            return False
        
        self.check_and_unlock_expired(train_number)
        
        return train.has_available_seats(seat_type)

    def get_seat_map(self, train_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.seat_map

    def display_seat_map(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.seat_map.display_map(seat_type)

    def lock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        seat = train.get_seat(seat_number)
        if seat is None:
            raise TrainError(f"座位 {seat_number} 不存在")
        
        if seat.status.value == "已售":
            raise SeatAlreadyOccupiedError(f"座位 {seat_number} 已售出")
        
        success = train.lock_seat(seat_number)
        if success:
            if self.data_file:
                self.save_to_file()
            return True
        return False

    def unlock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        success = train.unlock_seat(seat_number)
        if success:
            if self.data_file:
                self.save_to_file()
            return True
        return False

    def occupy_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        seat = train.get_seat(seat_number)
        if seat is None:
            raise TrainError(f"座位 {seat_number} 不存在")
        
        if seat.status.value == "已售":
            raise SeatAlreadyOccupiedError(f"座位 {seat_number} 已售出")
        
        success = train.occupy_seat(seat_number)
        if success:
            if self.data_file:
                self.save_to_file()
            return True
        return False

    def release_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        success = train.release_seat(seat_number)
        if success:
            if self.data_file:
                self.save_to_file()
            return True
        return False

    def get_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        return train.get_seat(seat_number)

    def book_seat(self, train_number, seat_number):
        return self.occupy_seat(train_number, seat_number)

    def return_seat(self, train_number, seat_number):
        return self.release_seat(train_number, seat_number)

    def check_and_unlock_expired(self, train_number=None, lock_timeout_seconds=300):
        expired_count = 0
        
        if train_number:
            train = self.get_train_by_number(train_number)
            if train is None:
                raise TrainNotFoundError(f"车次 {train_number} 不存在")
            expired_count = train.seat_map.check_and_unlock_expired(lock_timeout_seconds)
            if expired_count > 0 and self.data_file:
                self.save_to_file()
            return expired_count
        else:
            for train in self.trains:
                count = train.seat_map.check_and_unlock_expired(lock_timeout_seconds)
                expired_count += count
            if expired_count > 0 and self.data_file:
                self.save_to_file()
            return expired_count

    def get_all_stations(self):
        stations = set()
        for train in self.trains:
            stations.add(train.departure_station)
            stations.add(train.arrival_station)
        return sorted(list(stations))

    def get_train_info(self, train_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        
        info = {
            'train_number': train.train_number,
            'departure_station': train.departure_station,
            'arrival_station': train.arrival_station,
            'travel_date': train.travel_date,
            'departure_time': train.departure_time,
            'arrival_time': train.arrival_time,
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
