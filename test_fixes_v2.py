# -*- coding: utf-8 -*-
"""
火车站购票系统 - 修复验证测试脚本 v2
测试以下修复：
1. 价格乘数持久化（修改后保存，下次启动加载）
2. 超时检查自动调用（关键操作前自动清理超时座位）
"""

import sys
import io
import os
import json
import tempfile
import shutil
from datetime import date, time, datetime, timedelta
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
    def __init__(self, seat_number, seat_type, carriage, row, col, status=SeatStatus.AVAILABLE, locked_at=None):
        self.seat_number = seat_number
        self.seat_type = seat_type if isinstance(seat_type, SeatType) else SeatType.from_string(seat_type)
        self.carriage = carriage
        self.row = row
        self.col = col
        self.status = status if isinstance(status, SeatStatus) else SeatStatus.AVAILABLE
        self.locked_at = locked_at

    def is_lock_expired(self, lock_timeout_seconds=300):
        if self.status != SeatStatus.LOCKED or self.locked_at is None:
            return False
        elapsed = (datetime.now() - self.locked_at).total_seconds()
        return elapsed >= lock_timeout_seconds


class SeatMap:
    def __init__(self, train_number):
        self.train_number = train_number
        self.carriages = {}
        self._initialize_default_layout()

    def _initialize_default_layout(self):
        self._add_carriage(1, SeatType.BUSINESS, rows=2, seats_per_row=3)
        self._add_carriage(2, SeatType.FIRST, rows=3, seats_per_row=4)
        self._add_carriage(3, SeatType.SECOND, rows=5, seats_per_row=5)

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

    def occupy_seat(self, seat_number):
        seat = self.get_seat(seat_number)
        if seat and seat.status in [SeatStatus.AVAILABLE, SeatStatus.LOCKED]:
            seat.status = SeatStatus.OCCUPIED
            seat.locked_at = None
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

    def check_and_unlock_expired(self, lock_timeout_seconds=300):
        expired_count = 0
        for carriage_data in self.carriages.values():
            for seat in carriage_data['seats']:
                if seat.is_lock_expired(lock_timeout_seconds):
                    seat.status = SeatStatus.AVAILABLE
                    seat.locked_at = None
                    expired_count += 1
        return expired_count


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


class TrainManager:
    def __init__(self, train_data=None):
        self.trains = []
        if train_data is not None:
            for data in train_data:
                self.trains.append(self._create_train_from_tuple(data))
        else:
            self._initialize_default_trains()

    def _create_train_from_tuple(self, data):
        return Train(
            train_number=data[0],
            departure_station=data[1],
            arrival_station=data[2],
            travel_date=data[3],
            departure_time=data[4],
            arrival_time=data[5] if len(data) > 5 else time(0, 0),
            base_price=data[6],
        )

    def _initialize_default_trains(self):
        today = date.today()
        default_train_data = [
            ("G1001", "北京南", "上海虹桥", today, time(7, 0), time(11, 30), 553.0),
            ("G1003", "北京南", "上海虹桥", today, time(8, 30), time(13, 15), 553.0),
        ]
        for data in default_train_data:
            self.trains.append(self._create_train_from_tuple(data))

    def get_train_by_number(self, train_number):
        if not train_number:
            return None
        for train in self.trains:
            if train.train_number == train_number:
                return train
        return None

    def get_available_seats(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.get_available_seats(seat_type)

    def get_available_count(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.get_available_count(seat_type)

    def has_available_seats(self, train_number, seat_type=None):
        train = self.get_train_by_number(train_number)
        if train is None:
            return False
        
        self.check_and_unlock_expired(train_number)
        
        return train.has_available_seats(seat_type)

    def lock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        
        self.check_and_unlock_expired(train_number)
        
        return train.lock_seat(seat_number)

    def check_and_unlock_expired(self, train_number=None, lock_timeout_seconds=300):
        expired_count = 0
        if train_number:
            train = self.get_train_by_number(train_number)
            if train is None:
                raise ValueError(f"车次 {train_number} 不存在")
            expired_count = train.seat_map.check_and_unlock_expired(lock_timeout_seconds)
            return expired_count
        else:
            for train in self.trains:
                count = train.seat_map.check_and_unlock_expired(lock_timeout_seconds)
                expired_count += count
            return expired_count

    def get_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        return train.get_seat(seat_number)


def test_price_multiplier_persistence():
    print("=" * 60)
    print("测试1: 价格乘数持久化（修改后保存，下次启动加载）")
    print("=" * 60)
    
    all_passed = True
    
    SeatPricing.reset_to_default()
    SeatPricing._data_file = None
    
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = os.path.join(tmpdir, "config.json")
        
        print("\n  --- 设置配置文件路径 ---")
        SeatPricing.set_data_file(config_file)
        print(f"    配置文件: {config_file}")
        
        print("\n  --- 验证初始配置文件不存在 ---")
        if not os.path.exists(config_file):
            print("    [OK] 配置文件初始不存在")
        else:
            print("    [FAIL] 配置文件不应该存在")
            all_passed = False
        
        print("\n  --- 修改价格乘数并验证自动保存 ---")
        SeatPricing.set_multiplier(SeatType.BUSINESS, 3.0)
        SeatPricing.set_multiplier(SeatType.FIRST, 2.0)
        
        if os.path.exists(config_file):
            print("    [OK] 配置文件已创建")
        else:
            print("    [FAIL] 配置文件未创建")
            all_passed = False
        
        with open(config_file, 'r', encoding='utf-8') as f:
            saved_data = json.load(f)
        
        print(f"    保存的配置: {saved_data}")
        
        if (saved_data['multipliers'].get('商务座') == 3.0 and
            saved_data['multipliers'].get('一等座') == 2.0):
            print("    [OK] 价格乘数已正确保存")
        else:
            print("    [FAIL] 价格乘数保存错误")
            all_passed = False
        
        print("\n  --- 模拟重新启动系统，验证配置加载 ---")
        SeatPricing._multipliers = SeatPricing._DEFAULT_MULTIPLIERS.copy()
        
        print(f"    重置后商务座乘数: {SeatPricing._multipliers[SeatType.BUSINESS]}")
        
        load_success = SeatPricing.load_from_file()
        
        if load_success:
            print("    [OK] 配置加载成功")
        else:
            print("    [FAIL] 配置加载失败")
            all_passed = False
        
        current_multipliers = SeatPricing.get_multipliers()
        print(f"    加载后商务座乘数: {current_multipliers[SeatType.BUSINESS]}")
        print(f"    加载后一等座乘数: {current_multipliers[SeatType.FIRST]}")
        
        if (current_multipliers[SeatType.BUSINESS] == 3.0 and
            current_multipliers[SeatType.FIRST] == 2.0):
            print("    [OK] 价格乘数已正确加载")
        else:
            print("    [FAIL] 价格乘数加载错误")
            all_passed = False
        
        print("\n  --- 验证批量设置也会自动保存 ---")
        SeatPricing.set_multipliers({
            SeatType.BUSINESS: 2.8,
            SeatType.FIRST: 1.8,
            SeatType.SECOND: 1.1,
        })
        
        with open(config_file, 'r', encoding='utf-8') as f:
            saved_data2 = json.load(f)
        
        print(f"    批量设置后保存的配置: {saved_data2}")
        
        if (saved_data2['multipliers'].get('商务座') == 2.8 and
            saved_data2['multipliers'].get('一等座') == 1.8 and
            saved_data2['multipliers'].get('二等座') == 1.1):
            print("    [OK] 批量设置价格乘数已正确保存")
        else:
            print("    [FAIL] 批量设置价格乘数保存错误")
            all_passed = False
        
        print("\n  --- 验证重置默认值也会保存 ---")
        SeatPricing.reset_to_default()
        
        with open(config_file, 'r', encoding='utf-8') as f:
            saved_data3 = json.load(f)
        
        print(f"    重置后保存的配置: {saved_data3}")
        
        if (saved_data3['multipliers'].get('商务座') == 2.5 and
            saved_data3['multipliers'].get('一等座') == 1.5 and
            saved_data3['multipliers'].get('二等座') == 1.0):
            print("    [OK] 重置默认值已正确保存")
        else:
            print("    [FAIL] 重置默认值保存错误")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 价格乘数持久化测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_auto_timeout_check():
    print("\n" + "=" * 60)
    print("测试2: 超时检查自动调用（关键操作前自动清理）")
    print("=" * 60)
    
    all_passed = True
    
    tm = TrainManager()
    
    print("\n  --- 锁定一些座位 ---")
    train = tm.get_train_by_number("G1001")
    available_seats = train.get_available_seats(SeatType.SECOND)
    
    test_seat1 = available_seats[0]
    test_seat2 = available_seats[1]
    test_seat3 = available_seats[2]
    
    print(f"    锁定座位: {test_seat1.seat_number}, {test_seat2.seat_number}, {test_seat3.seat_number}")
    
    tm.lock_seat("G1001", test_seat1.seat_number)
    tm.lock_seat("G1001", test_seat2.seat_number)
    tm.lock_seat("G1001", test_seat3.seat_number)
    
    seat1_after = tm.get_seat("G1001", test_seat1.seat_number)
    seat2_after = tm.get_seat("G1001", test_seat2.seat_number)
    seat3_after = tm.get_seat("G1001", test_seat3.seat_number)
    
    print(f"    锁定后状态: {seat1_after.status.value}, {seat2_after.status.value}, {seat3_after.status.value}")
    
    if (seat1_after.status == SeatStatus.LOCKED and
        seat2_after.status == SeatStatus.LOCKED and
        seat3_after.status == SeatStatus.LOCKED):
        print("    [OK] 座位锁定成功")
    else:
        print("    [FAIL] 座位锁定失败")
        all_passed = False
    
    print("\n  --- 模拟部分座位超时 ---")
    seat2_obj = tm.get_seat("G1001", test_seat2.seat_number)
    seat3_obj = tm.get_seat("G1001", test_seat3.seat_number)
    
    seat2_obj.locked_at = datetime.now() - timedelta(seconds=400)
    seat3_obj.locked_at = datetime.now() - timedelta(seconds=400)
    
    print(f"    {test_seat2.seat_number} 锁定时间: {seat2_obj.locked_at} (超时)")
    print(f"    {test_seat3.seat_number} 锁定时间: {seat3_obj.locked_at} (超时)")
    print(f"    {test_seat1.seat_number} 锁定时间: {seat1_after.locked_at} (未超时)")
    
    print("\n  --- 调用关键方法，验证自动超时检查 ---")
    
    available_count_before = train.get_available_count(SeatType.SECOND)
    print(f"    调用 get_available_count 前可用座位数: {available_count_before}")
    
    available_count_after = tm.get_available_count("G1001", SeatType.SECOND)
    print(f"    调用 get_available_count 后可用座位数: {available_count_after}")
    
    if available_count_after > available_count_before:
        print("    [OK] get_available_count 触发了超时自动解锁")
    else:
        print("    [FAIL] get_available_count 应该触发超时自动解锁")
        all_passed = False
    
    seat1_check = tm.get_seat("G1001", test_seat1.seat_number)
    seat2_check = tm.get_seat("G1001", test_seat2.seat_number)
    seat3_check = tm.get_seat("G1001", test_seat3.seat_number)
    
    print(f"    {test_seat1.seat_number} 状态: {seat1_check.status.value} (预期: 锁定)")
    print(f"    {test_seat2.seat_number} 状态: {seat2_check.status.value} (预期: 可用)")
    print(f"    {test_seat3.seat_number} 状态: {seat3_check.status.value} (预期: 可用)")
    
    if (seat1_check.status == SeatStatus.LOCKED and
        seat2_check.status == SeatStatus.AVAILABLE and
        seat3_check.status == SeatStatus.AVAILABLE):
        print("    [OK] 超时座位已自动解锁，未超时座位保持锁定")
    else:
        print("    [FAIL] 超时解锁逻辑错误")
        all_passed = False
    
    print("\n  --- 验证其他关键方法也触发超时检查 ---")
    
    test_seat4 = tm.get_seat("G1001", test_seat1.seat_number)
    test_seat4.locked_at = datetime.now() - timedelta(seconds=500)
    
    print(f"    {test_seat1.seat_number} 锁定时间修改为超时: {test_seat4.locked_at}")
    
    has_available = tm.has_available_seats("G1001", SeatType.SECOND)
    print(f"    调用 has_available_seats 后...")
    
    seat1_final = tm.get_seat("G1001", test_seat1.seat_number)
    print(f"    {test_seat1.seat_number} 状态: {seat1_final.status.value} (预期: 可用)")
    
    if seat1_final.status == SeatStatus.AVAILABLE:
        print("    [OK] has_available_seats 也触发了超时自动解锁")
    else:
        print("    [FAIL] has_available_seats 应该触发超时自动解锁")
        all_passed = False
    
    print("\n  --- 验证 get_available_seats 也触发超时检查 ---")
    tm2 = TrainManager()
    train2 = tm2.get_train_by_number("G1003")
    available_seats2 = train2.get_available_seats(SeatType.SECOND)
    test_seat5 = available_seats2[0]
    
    tm2.lock_seat("G1003", test_seat5.seat_number)
    seat5_obj = tm2.get_seat("G1003", test_seat5.seat_number)
    seat5_obj.locked_at = datetime.now() - timedelta(seconds=600)
    
    available_seats_list = tm2.get_available_seats("G1003", SeatType.SECOND)
    seat5_check = tm2.get_seat("G1003", test_seat5.seat_number)
    
    print(f"    调用 get_available_seats 后 {test_seat5.seat_number} 状态: {seat5_check.status.value}")
    
    if seat5_check.status == SeatStatus.AVAILABLE:
        print("    [OK] get_available_seats 也触发了超时自动解锁")
    else:
        print("    [FAIL] get_available_seats 应该触发超时自动解锁")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 超时检查自动调用测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def main():
    print("\n" + "=" * 60)
    print("火车站购票系统 - 修复验证测试套件 v2")
    print("=" * 60)
    print("\n  验证以下修复：")
    print("  1. 价格乘数持久化（修改后保存，下次启动加载）")
    print("  2. 超时检查自动调用（关键操作前自动清理超时座位）\n")
    
    results = []
    
    results.append(("价格乘数持久化", test_price_multiplier_persistence()))
    results.append(("超时检查自动调用", test_auto_timeout_check()))
    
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
        print("修复已验证：价格乘数持久化、超时检查自动调用")
    else:
        print("部分测试未通过，请检查代码！")
    print("=" * 60)


if __name__ == "__main__":
    main()
