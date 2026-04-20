# -*- coding: utf-8 -*-
"""
火车站购票系统 - 完全独立测试脚本
此文件包含所有必要的类定义，不依赖任何外部模块文件
"""

import sys
import io
import json
import os
import random
import string
import tempfile
from datetime import date, time


sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


class Train:
    def __init__(
        self,
        train_number,
        departure_station,
        arrival_station,
        travel_date,
        departure_time,
        arrival_time,
        price,
        total_seats,
        available_seats,
    ):
        self.train_number = train_number
        self.departure_station = departure_station
        self.arrival_station = arrival_station
        self.travel_date = travel_date
        self.departure_time = departure_time
        self.arrival_time = arrival_time
        self.price = price
        self.total_seats = total_seats
        self.available_seats = available_seats

    def has_available_seats(self, count=1):
        return self.available_seats >= count

    def to_dict(self):
        return {
            'train_number': self.train_number,
            'departure_station': self.departure_station,
            'arrival_station': self.arrival_station,
            'travel_date': self.travel_date.isoformat() if self.travel_date else None,
            'departure_time': self.departure_time.strftime('%H:%M:%S') if self.departure_time else None,
            'arrival_time': self.arrival_time.strftime('%H:%M:%S') if self.arrival_time else None,
            'price': self.price,
            'total_seats': self.total_seats,
            'available_seats': self.available_seats,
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
        
        return cls(
            train_number=data['train_number'],
            departure_station=data['departure_station'],
            arrival_station=data['arrival_station'],
            travel_date=travel_date,
            departure_time=departure_time,
            arrival_time=arrival_time,
            price=data['price'],
            total_seats=data['total_seats'],
            available_seats=data['available_seats'],
        )

    def __repr__(self):
        return f"Train({self.train_number}, {self.departure_station}->{self.arrival_station})"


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
        price,
        status="已支付",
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
        self.price = price
        self.status = status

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
            'price': self.price,
            'status': self.status,
        }

    @classmethod
    def from_dict(cls, data):
        travel_date = date.fromisoformat(data['travel_date']) if data.get('travel_date') else None
        departure_time = None
        if data.get('departure_time'):
            t = data['departure_time'].split(':')
            departure_time = time(int(t[0]), int(t[1]), int(t[2]) if len(t) > 2 else 0)
        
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
            price=data['price'],
            status=data.get('status', '已支付'),
        )

    def __repr__(self):
        return f"Order({self.order_id}, {self.train_number}, {self.status})"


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

    def search_trains(self, departure_station=None, arrival_station=None, travel_date=None):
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

    def create_order(self, train_number, departure_station, arrival_station,
                     travel_date, departure_time, passenger_name, id_number,
                     seat_number, price):
        if not all([train_number, departure_station, arrival_station, 
                    travel_date, passenger_name, id_number, seat_number]):
            raise InvalidOrderError("订单信息不完整")

        if self._has_existing_booking(id_number, train_number, travel_date):
            raise DuplicateBookingError(
                f"乘客 {passenger_name} 已购买 {train_number} 次列车车票，每人每车次限购车票一张"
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


def create_test_train_data():
    today = date.today()
    return [
        ("T001", "站A", "站B", today, time(8, 0), time(9, 0), 100.0, 2, 2),
        ("T002", "站B", "站C", today, time(10, 0), time(11, 0), 50.0, 1, 1),
    ]


def test_standalone():
    print("=" * 60)
    print("测试1: 验证脚本独立运行（不依赖外部文件）")
    print("=" * 60)
    
    forbidden_imports = ['models', 'train_manager', 'order_manager']
    import sys
    
    for module_name in forbidden_imports:
        if module_name in sys.modules:
            print(f"  [FAIL] 错误地导入了外部模块: {module_name}")
            return False
        else:
            print(f"  [OK] 未导入外部模块: {module_name}")
    
    print("\n  [PASS] 脚本完全独立运行")
    return True


def test_boundary_conditions():
    print("\n" + "=" * 60)
    print("测试2: 边界情况测试")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    om = OrderManager()
    today = date.today()
    
    all_passed = True
    
    print("\n  --- 测试无效车次号 ---")
    try:
        tm.book_seat("INVALID999")
        print("    [FAIL] 应该抛出 TrainNotFoundError")
        all_passed = False
    except TrainNotFoundError as e:
        print(f"    [OK] 正确抛出异常: {e}")
    
    print("\n  --- 测试余票为0时购票 ---")
    train_t002 = tm.get_train_by_number("T002")
    print(f"    T002 原始余票: {train_t002.available_seats}")
    
    tm.book_seat("T002")
    print(f"    购买1张后余票: {train_t002.available_seats}")
    
    try:
        tm.book_seat("T002")
        print("    [FAIL] 应该抛出 NoSeatsAvailableError")
        all_passed = False
    except NoSeatsAvailableError as e:
        print(f"    [OK] 正确抛出异常: {e}")
    
    print("\n  --- 测试取消不存在的订单 ---")
    try:
        om.cancel_order("NONEXIST")
        print("    [FAIL] 应该抛出 OrderNotFoundError")
        all_passed = False
    except OrderNotFoundError as e:
        print(f"    [OK] 正确抛出异常: {e}")
    
    print("\n  --- 测试重复取消订单 ---")
    tm2 = TrainManager(train_data=create_test_train_data())
    om2 = OrderManager()
    
    tm2.book_seat("T001")
    order = om2.create_order(
        train_number="T001",
        departure_station="站A",
        arrival_station="站B",
        travel_date=today,
        departure_time=time(8, 0),
        passenger_name="测试用户",
        id_number="1234567890",
        seat_number="1号",
        price=100.0,
    )
    print(f"    创建订单: {order.order_id}")
    
    om2.cancel_order(order.order_id)
    print(f"    第一次取消成功，状态: {order.status}")
    
    try:
        om2.cancel_order(order.order_id)
        print("    [FAIL] 应该抛出 OrderAlreadyCancelledError")
        all_passed = False
    except OrderAlreadyCancelledError as e:
        print(f"    [OK] 正确抛出异常: {e}")
    
    if all_passed:
        print("\n  [PASS] 所有边界情况测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_one_person_one_ticket():
    print("\n" + "=" * 60)
    print("测试3: 一人一车一票规则")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    om = OrderManager()
    today = date.today()
    
    all_passed = True
    
    print("\n  --- 测试同一人购买同一车次 ---")
    passenger_name = "张三"
    id_number = "110101199001011234"
    
    tm.book_seat("T001")
    order1 = om.create_order(
        train_number="T001",
        departure_station="站A",
        arrival_station="站B",
        travel_date=today,
        departure_time=time(8, 0),
        passenger_name=passenger_name,
        id_number=id_number,
        seat_number="1号",
        price=100.0,
    )
    print(f"    第一次购买成功，订单号: {order1.order_id}")
    
    try:
        tm.book_seat("T001")
        om.create_order(
            train_number="T001",
            departure_station="站A",
            arrival_station="站B",
            travel_date=today,
            departure_time=time(8, 0),
            passenger_name=passenger_name,
            id_number=id_number,
            seat_number="2号",
            price=100.0,
        )
        tm.return_seat("T001")
        print("    [FAIL] 应该抛出 DuplicateBookingError")
        all_passed = False
    except DuplicateBookingError as e:
        tm.return_seat("T001")
        print(f"    [OK] 正确抛出异常，阻止重复购票")
    
    print("\n  --- 验证不同人可以购买同一车次 ---")
    try:
        tm.book_seat("T001")
        order2 = om.create_order(
            train_number="T001",
            departure_station="站A",
            arrival_station="站B",
            travel_date=today,
            departure_time=time(8, 0),
            passenger_name="李四",
            id_number="110101199001011235",
            seat_number="2号",
            price=100.0,
        )
        print(f"    李四购买成功，订单号: {order2.order_id}")
        print("    [OK] 不同人可以购买同一车次")
    except DuplicateBookingError as e:
        print(f"    [FAIL] 不应该阻止不同人购票")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 一人一车一票规则测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_persistence():
    print("\n" + "=" * 60)
    print("测试4: 数据持久化测试（文件读写）")
    print("=" * 60)
    
    all_passed = True
    today = date.today()
    
    with tempfile.TemporaryDirectory() as tmpdir:
        train_file = os.path.join(tmpdir, "trains.json")
        order_file = os.path.join(tmpdir, "orders.json")
        
        print(f"\n  --- 创建测试数据并保存 ---")
        test_data = [
            ("T001", "站A", "站B", today, time(8, 0), time(9, 0), 100.0, 10, 10),
            ("T002", "站B", "站C", today, time(10, 0), time(11, 0), 50.0, 5, 5),
        ]
        
        tm1 = TrainManager(train_data=test_data, data_file=train_file)
        om1 = OrderManager(data_file=order_file)
        
        print(f"    创建 TrainManager，车次数量: {len(tm1.get_all_trains())}")
        
        tm1.save_to_file()
        print(f"    保存车次数据到: {train_file}")
        
        tm1.book_seat("T001")
        order = om1.create_order(
            train_number="T001",
            departure_station="站A",
            arrival_station="站B",
            travel_date=today,
            departure_time=time(8, 0),
            passenger_name="测试用户",
            id_number="123456",
            seat_number="1号",
            price=100.0,
        )
        print(f"    购买车票，创建订单: {order.order_id}")
        
        print(f"\n  --- 验证文件存在 ---")
        if os.path.exists(train_file):
            print(f"    [OK] 车次数据文件已创建")
        else:
            print(f"    [FAIL] 车次数据文件未创建")
            all_passed = False
        
        if os.path.exists(order_file):
            print(f"    [OK] 订单数据文件已创建")
        else:
            print(f"    [FAIL] 订单数据文件未创建")
            all_passed = False
        
        print(f"\n  --- 从文件重新加载数据 ---")
        tm2 = TrainManager(data_file=train_file)
        om2 = OrderManager(data_file=order_file)
        
        trains = tm2.get_all_trains()
        print(f"    加载车次数量: {len(trains)}")
        
        t001 = tm2.get_train_by_number("T001")
        print(f"    T001 余票: {t001.available_seats} (预期: 9)")
        
        if t001.available_seats == 9:
            print("    [OK] 余票数据正确持久化")
        else:
            print("    [FAIL] 余票数据未正确持久化")
            all_passed = False
        
        orders = om2.get_all_orders()
        print(f"    加载订单数量: {len(orders)}")
        
        if len(orders) == 1:
            print("    [OK] 订单数据正确持久化")
            print(f"    订单号: {orders[0].order_id}")
            print(f"    乘客: {orders[0].passenger_name}")
            print(f"    状态: {orders[0].status}")
        else:
            print("    [FAIL] 订单数据未正确持久化")
            all_passed = False
        
        print(f"\n  --- 验证数据一致性 ---")
        if trains[0].train_number == "T001":
            print("    [OK] 车次信息正确")
        else:
            print("    [FAIL] 车次信息错误")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 数据持久化测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def main():
    print("\n" + "=" * 60)
    print("火车站购票系统 - 独立测试套件")
    print("=" * 60)
    print("\n  此测试脚本完全独立，不依赖任何外部模块文件\n")
    
    results = []
    
    results.append(("独立运行", test_standalone()))
    results.append(("边界情况", test_boundary_conditions()))
    results.append(("一人一车一票", test_one_person_one_ticket()))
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
        print("系统完全独立、健壮、支持数据持久化！")
    else:
        print("部分测试未通过，请检查代码！")
    print("=" * 60)


if __name__ == "__main__":
    main()
