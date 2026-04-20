import json
import os
from datetime import date, time
from models import Train


class TrainError(Exception):
    pass


class TrainNotFoundError(TrainError):
    pass


class NoSeatsAvailableError(TrainError):
    pass


class InvalidOperationError(TrainError):
    pass


class TrainManager:
    def __init__(self, train_data=None, data_file=None):
        self.trains = []
        self.data_file = data_file
        
        if train_data is not None:
            for data in train_data:
                self.trains.append(Train(*data))
        elif data_file and os.path.exists(data_file):
            self.load_from_file(data_file)
        else:
            self._initialize_default_trains()

    def _initialize_default_trains(self):
        today = date.today()
        tomorrow = date(today.year, today.month, today.day + 1)
        day_after = date(today.year, today.month, today.day + 2)

        default_train_data = [
            ("G1001", "北京南", "上海虹桥", today, time(7, 0), time(11, 30), 553.0, 100, 100),
            ("G1003", "北京南", "上海虹桥", today, time(8, 30), time(13, 15), 553.0, 100, 85),
            ("G1005", "北京南", "上海虹桥", tomorrow, time(9, 0), time(13, 45), 553.0, 100, 100),
            ("G2001", "上海虹桥", "杭州东", today, time(10, 0), time(11, 15), 73.0, 80, 80),
            ("G2003", "上海虹桥", "杭州东", tomorrow, time(14, 30), time(15, 45), 73.0, 80, 60),
            ("G3001", "广州南", "深圳北", today, time(11, 0), time(11, 30), 74.5, 120, 120),
            ("G3003", "广州南", "深圳北", tomorrow, time(16, 0), time(16, 30), 74.5, 120, 45),
            ("G4001", "成都东", "重庆西", today, time(12, 0), time(13, 30), 96.5, 90, 90),
            ("G4003", "成都东", "重庆西", day_after, time(18, 0), time(19, 30), 96.5, 90, 70),
            ("G5001", "西安北", "郑州东", today, time(13, 0), time(15, 30), 239.0, 110, 110),
            ("G5003", "西安北", "郑州东", tomorrow, time(20, 0), time(22, 30), 239.0, 110, 55),
            ("G6001", "武汉", "长沙南", today, time(14, 0), time(16, 15), 164.5, 95, 95),
        ]

        for data in default_train_data:
            self.trains.append(Train(*data))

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

    def search_trains(
        self,
        departure_station=None,
        arrival_station=None,
        travel_date=None,
    ):
        results = self.trains

        if departure_station:
            results = [t for t in results if t.departure_station == departure_station]
        if arrival_station:
            results = [t for t in results if t.arrival_station == arrival_station]
        if travel_date:
            results = [t for t in results if t.travel_date == travel_date]

        return results

    def get_train_by_number(self, train_number):
        if not train_number:
            return None
        for train in self.trains:
            if train.train_number == train_number:
                return train
        return None

    def book_seat(self, train_number):
        train = self.get_train_by_number(train_number)
        
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        if train.available_seats <= 0:
            raise NoSeatsAvailableError(f"车次 {train_number} 余票不足")
        
        train.available_seats -= 1
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def return_seat(self, train_number):
        train = self.get_train_by_number(train_number)
        
        if train is None:
            raise TrainNotFoundError(f"车次 {train_number} 不存在")
        
        if train.available_seats >= train.total_seats:
            raise InvalidOperationError(f"车次 {train_number} 余票已满，无法返还")
        
        train.available_seats += 1
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def get_all_stations(self):
        stations = set()
        for train in self.trains:
            stations.add(train.departure_station)
            stations.add(train.arrival_station)
        return sorted(list(stations))
