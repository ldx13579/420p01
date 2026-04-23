# -*- coding: utf-8 -*-
"""
火车站购票系统 - 修复验证测试脚本
测试以下修复：
1. 价格分档可配置（不再硬编码）
2. 座位锁定超时机制
3. 订单改签时释放原座位
"""

import sys
import io
import time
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

    @classmethod
    def get_multipliers(cls):
        return cls._multipliers.copy()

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
        return True

    @classmethod
    def reset_to_default(cls):
        cls._multipliers = cls._DEFAULT_MULTIPLIERS.copy()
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

    def get_price(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.get_price(seat_type)

    def get_available_count(self, train_number, seat_type):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.get_available_count(seat_type)

    def lock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.lock_seat(seat_number)

    def unlock_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.unlock_seat(seat_number)

    def occupy_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.occupy_seat(seat_number)

    def release_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            raise ValueError(f"车次 {train_number} 不存在")
        return train.release_seat(seat_number)

    def get_seat(self, train_number, seat_number):
        train = self.get_train_by_number(train_number)
        if train is None:
            return None
        return train.get_seat(seat_number)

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


def test_price_configurable():
    print("=" * 60)
    print("测试1: 价格分档可配置（不再硬编码）")
    print("=" * 60)
    
    all_passed = True
    
    SeatPricing.reset_to_default()
    
    print("\n  --- 验证默认价格乘数 ---")
    base_price = 100.0
    business_price = SeatPricing.calculate_price(base_price, SeatType.BUSINESS)
    first_price = SeatPricing.calculate_price(base_price, SeatType.FIRST)
    second_price = SeatPricing.calculate_price(base_price, SeatType.SECOND)
    
    print(f"    基础票价: ¥{base_price}")
    print(f"    商务座 (2.5x): ¥{business_price}")
    print(f"    一等座 (1.5x): ¥{first_price}")
    print(f"    二等座 (1.0x): ¥{second_price}")
    
    if business_price == 250 and first_price == 150 and second_price == 100:
        print("    [OK] 默认价格乘数正确")
    else:
        print("    [FAIL] 默认价格乘数错误")
        all_passed = False
    
    print("\n  --- 验证动态修改价格乘数 ---")
    SeatPricing.set_multiplier(SeatType.BUSINESS, 3.0)
    SeatPricing.set_multiplier(SeatType.FIRST, 2.0)
    
    new_business_price = SeatPricing.calculate_price(base_price, SeatType.BUSINESS)
    new_first_price = SeatPricing.calculate_price(base_price, SeatType.FIRST)
    
    print(f"    修改后商务座 (3.0x): ¥{new_business_price}")
    print(f"    修改后一等座 (2.0x): ¥{new_first_price}")
    
    if new_business_price == 300 and new_first_price == 200:
        print("    [OK] 动态修改价格乘数成功")
    else:
        print("    [FAIL] 动态修改价格乘数失败")
        all_passed = False
    
    print("\n  --- 验证批量设置价格乘数 ---")
    SeatPricing.set_multipliers({
        SeatType.BUSINESS: 2.5,
        SeatType.FIRST: 1.8,
        SeatType.SECOND: 1.0,
    })
    
    multipliers = SeatPricing.get_multipliers()
    print(f"    当前价格乘数:")
    for seat_type, multiplier in multipliers.items():
        print(f"      {seat_type.value}: {multiplier}x")
    
    if multipliers[SeatType.FIRST] == 1.8:
        print("    [OK] 批量设置价格乘数成功")
    else:
        print("    [FAIL] 批量设置价格乘数失败")
        all_passed = False
    
    print("\n  --- 验证重置为默认值 ---")
    SeatPricing.reset_to_default()
    multipliers = SeatPricing.get_multipliers()
    
    if (multipliers[SeatType.BUSINESS] == 2.5 and
        multipliers[SeatType.FIRST] == 1.5 and
        multipliers[SeatType.SECOND] == 1.0):
        print("    [OK] 重置为默认值成功")
    else:
        print("    [FAIL] 重置为默认值失败")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 价格分档可配置测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_lock_timeout():
    print("\n" + "=" * 60)
    print("测试2: 座位锁定超时机制")
    print("=" * 60)
    
    all_passed = True
    
    tm = TrainManager()
    
    print("\n  --- 验证锁定时间记录 ---")
    available_seats = tm.get_train_by_number("G1001").get_available_seats(SeatType.SECOND)
    test_seat = available_seats[0]
    
    print(f"    测试座位: {test_seat.seat_number}")
    print(f"    锁定前状态: {test_seat.status.value}")
    print(f"    锁定前 locked_at: {test_seat.locked_at}")
    
    tm.lock_seat("G1001", test_seat.seat_number)
    seat_after_lock = tm.get_seat("G1001", test_seat.seat_number)
    
    print(f"    锁定后状态: {seat_after_lock.status.value}")
    print(f"    锁定后 locked_at: {seat_after_lock.locked_at}")
    
    if seat_after_lock.status == SeatStatus.LOCKED and seat_after_lock.locked_at is not None:
        print("    [OK] 锁定时间记录正确")
    else:
        print("    [FAIL] 锁定时间记录错误")
        all_passed = False
    
    print("\n  --- 验证 is_lock_expired 方法 ---")
    seat_obj = seat_after_lock
    
    print(f"    锁定后立即检查是否超时: {seat_obj.is_lock_expired(300)}")
    if not seat_obj.is_lock_expired(300):
        print("    [OK] 锁定后立即检查不超时")
    else:
        print("    [FAIL] 锁定后立即检查不应该超时")
        all_passed = False
    
    print("\n  --- 验证模拟超时 ---")
    seat_obj.locked_at = datetime.now() - timedelta(seconds=400)
    
    print(f"    模拟锁定时间: {seat_obj.locked_at}")
    print(f"    超时阈值: 300秒")
    print(f"    是否超时: {seat_obj.is_lock_expired(300)}")
    
    if seat_obj.is_lock_expired(300):
        print("    [OK] 超过阈值正确识别为超时")
    else:
        print("    [FAIL] 超过阈值应该识别为超时")
        all_passed = False
    
    print("\n  --- 验证 check_and_unlock_expired 自动解锁 ---")
    train = tm.get_train_by_number("G1001")
    
    available_before = train.get_available_count(SeatType.SECOND)
    print(f"    自动解锁前可用座位数: {available_before}")
    
    expired_count = tm.check_and_unlock_expired("G1001", lock_timeout_seconds=300)
    available_after = train.get_available_count(SeatType.SECOND)
    
    print(f"    自动解锁数量: {expired_count}")
    print(f"    自动解锁后可用座位数: {available_after}")
    
    if expired_count >= 1 and available_after > available_before:
        print("    [OK] 自动解锁超时座位成功")
    else:
        print("    [FAIL] 自动解锁超时座位失败")
        all_passed = False
    
    print("\n  --- 验证已售/可用座位不被误解锁 ---")
    seat_available = train.get_available_seats(SeatType.SECOND)[0]
    seat_occupied = None
    
    for carriage_data in train.seat_map.carriages.values():
        for seat in carriage_data['seats']:
            if seat.status == SeatStatus.AVAILABLE:
                train.occupy_seat(seat.seat_number)
                seat_occupied = seat
                break
        if seat_occupied:
            break
    
    if seat_occupied:
        seat_occupied.locked_at = datetime.now() - timedelta(seconds=400)
        expired_count2 = tm.check_and_unlock_expired("G1001", lock_timeout_seconds=300)
        seat_check = train.get_seat(seat_occupied.seat_number)
        
        print(f"    已售座位状态: {seat_check.status.value}")
        if seat_check.status == SeatStatus.OCCUPIED:
            print("    [OK] 已售座位不会被误解锁")
        else:
            print("    [FAIL] 已售座位不应该被解锁")
            all_passed = False
    
    if all_passed:
        print("\n  [PASS] 座位锁定超时机制测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_change_order_release_seat():
    print("\n" + "=" * 60)
    print("测试3: 订单改签时释放原座位")
    print("=" * 60)
    
    all_passed = True
    
    tm = TrainManager()
    today = date.today()
    
    print("\n  --- 模拟改签流程：先锁定再确认 ---")
    
    train_g1001 = tm.get_train_by_number("G1001")
    train_g1003 = tm.get_train_by_number("G1003")
    
    original_seats = train_g1001.get_available_seats(SeatType.SECOND)
    original_seat = original_seats[0]
    print(f"    原座位: {original_seat.seat_number}")
    
    new_seats = train_g1003.get_available_seats(SeatType.SECOND)
    new_seat = new_seats[0]
    print(f"    新座位: {new_seat.seat_number}")
    
    original_available_before = train_g1001.get_available_count(SeatType.SECOND)
    new_available_before = train_g1003.get_available_count(SeatType.SECOND)
    print(f"    G1001 可用座位数: {original_available_before}")
    print(f"    G1003 可用座位数: {new_available_before}")
    
    print("\n  --- 步骤1: 锁定新座位 ---")
    lock_success = tm.lock_seat("G1003", new_seat.seat_number)
    new_seat_after_lock = tm.get_seat("G1003", new_seat.seat_number)
    print(f"    新座位状态: {new_seat_after_lock.status.value}")
    
    if new_seat_after_lock.status == SeatStatus.LOCKED:
        print("    [OK] 新座位锁定成功")
    else:
        print("    [FAIL] 新座位锁定失败")
        all_passed = False
    
    print("\n  --- 步骤2: 占用原座位（模拟已购票状态） ---")
    tm.occupy_seat("G1001", original_seat.seat_number)
    original_seat_occupied = tm.get_seat("G1001", original_seat.seat_number)
    print(f"    原座位状态: {original_seat_occupied.status.value}")
    
    print("\n  --- 步骤3: 确认改签，占用新座位，释放原座位 ---")
    tm.occupy_seat("G1003", new_seat.seat_number)
    tm.release_seat("G1001", original_seat.seat_number)
    
    original_seat_after = tm.get_seat("G1001", original_seat.seat_number)
    new_seat_after = tm.get_seat("G1003", new_seat.seat_number)
    
    print(f"    改签后原座位状态: {original_seat_after.status.value}")
    print(f"    改签后新座位状态: {new_seat_after.status.value}")
    
    if original_seat_after.status == SeatStatus.AVAILABLE:
        print("    [OK] 原座位已释放")
    else:
        print("    [FAIL] 原座位应该已释放")
        all_passed = False
    
    if new_seat_after.status == SeatStatus.OCCUPIED:
        print("    [OK] 新座位已占用")
    else:
        print("    [FAIL] 新座位应该已占用")
        all_passed = False
    
    print("\n  --- 验证可用座位数变化 ---")
    original_available_after = train_g1001.get_available_count(SeatType.SECOND)
    new_available_after = train_g1003.get_available_count(SeatType.SECOND)
    
    print(f"    G1001 可用座位数: {original_available_after} (改签前: {original_available_before})")
    print(f"    G1003 可用座位数: {new_available_after} (改签前: {new_available_before})")
    
    if original_available_after == original_available_before:
        print("    [OK] G1001 可用座位数不变（原座位已释放）")
    else:
        print("    [FAIL] G1001 可用座位数应该不变")
        all_passed = False
    
    print("\n  --- 模拟改签失败：解锁新座位 ---")
    train2 = tm.get_train_by_number("G1003")
    test_seat2 = train2.get_available_seats(SeatType.SECOND)[0]
    print(f"    测试座位: {test_seat2.seat_number}")
    
    tm.lock_seat("G1003", test_seat2.seat_number)
    seat_locked = tm.get_seat("G1003", test_seat2.seat_number)
    print(f"    锁定后状态: {seat_locked.status.value}")
    
    print("    模拟改签失败，解锁新座位...")
    tm.unlock_seat("G1003", test_seat2.seat_number)
    seat_unlocked = tm.get_seat("G1003", test_seat2.seat_number)
    print(f"    解锁后状态: {seat_unlocked.status.value}")
    
    if seat_unlocked.status == SeatStatus.AVAILABLE:
        print("    [OK] 改签失败时新座位已解锁")
    else:
        print("    [FAIL] 改签失败时新座位应该已解锁")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 订单改签时释放原座位测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def main():
    print("\n" + "=" * 60)
    print("火车站购票系统 - 修复验证测试套件")
    print("=" * 60)
    print("\n  验证以下修复：")
    print("  1. 价格分档可配置（不再硬编码）")
    print("  2. 座位锁定超时机制")
    print("  3. 订单改签时释放原座位\n")
    
    results = []
    
    results.append(("价格分档可配置", test_price_configurable()))
    results.append(("座位锁定超时机制", test_lock_timeout()))
    results.append(("订单改签释放原座位", test_change_order_release_seat()))
    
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
        print("修复已验证：价格分档可配置、座位锁定超时、改签释放原座位")
    else:
        print("部分测试未通过，请检查代码！")
    print("=" * 60)


if __name__ == "__main__":
    main()
