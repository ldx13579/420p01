from datetime import date, time
from typing import List, Optional
from models import Train


class TrainManager:
    def __init__(self):
        self.trains: List[Train] = []
        self._initialize_trains()

    def _initialize_trains(self):
        today = date.today()
        tomorrow = date(today.year, today.month, today.day + 1)
        day_after = date(today.year, today.month, today.day + 2)

        train_data = [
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

        for data in train_data:
            self.trains.append(Train(*data))

    def get_all_trains(self) -> List[Train]:
        return self.trains

    def search_trains(
        self,
        departure_station: Optional[str] = None,
        arrival_station: Optional[str] = None,
        travel_date: Optional[date] = None,
    ) -> List[Train]:
        results = self.trains

        if departure_station:
            results = [t for t in results if t.departure_station == departure_station]
        if arrival_station:
            results = [t for t in results if t.arrival_station == arrival_station]
        if travel_date:
            results = [t for t in results if t.travel_date == travel_date]

        return results

    def get_train_by_number(self, train_number: str) -> Optional[Train]:
        for train in self.trains:
            if train.train_number == train_number:
                return train
        return None

    def book_seat(self, train_number: str) -> bool:
        train = self.get_train_by_number(train_number)
        if train and train.available_seats > 0:
            train.available_seats -= 1
            return True
        return False

    def return_seat(self, train_number: str) -> bool:
        train = self.get_train_by_number(train_number)
        if train and train.available_seats < train.total_seats:
            train.available_seats += 1
            return True
        return False

    def get_all_stations(self) -> List[str]:
        stations = set()
        for train in self.trains:
            stations.add(train.departure_station)
            stations.add(train.arrival_station)
        return sorted(list(stations))
