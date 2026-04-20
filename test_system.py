# -*- coding: utf-8 -*-
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from datetime import date, time

from models import Train, Order
from train_manager import (
    TrainManager,
    TrainError,
    TrainNotFoundError,
    NoSeatsAvailableError,
    InvalidOperationError
)
from order_manager import (
    OrderManager,
    OrderError,
    OrderNotFoundError,
    OrderAlreadyCancelledError,
    DuplicateBookingError,
    InvalidOrderError
)


def create_test_train_data():
    today = date.today()
    return [
        ("T001", "站A", "站B", today, time(8, 0), time(9, 0), 100.0, 2, 2),
        ("T002", "站B", "站C", today, time(10, 0), time(11, 0), 50.0, 1, 1),
        ("T003", "站A", "站C", today, time(12, 0), time(14, 0), 150.0, 5, 5),
    ]


def test_no_external_dependencies():
    print("=" * 60)
    print("测试1: 无外部模块依赖验证")
    print("=" * 60)
    
    import sys
    import types
    
    forbidden_modules = ['dataclasses', 'uuid', 'typing']
    
    for module_name in forbidden_modules:
        if module_name in sys.modules:
            print(f"  [FAIL] 发现依赖外部模块: {module_name}")
            return False
        else:
            print(f"  [OK] 未使用 {module_name}")
    
    print("\n  [PASS] 所有模块都是Python内置模块")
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
    
    print("\n  --- 测试余票已满时返还 ---")
    train_t003 = tm.get_train_by_number("T003")
    print(f"    T003 原始余票: {train_t003.available_seats} (满座)")
    
    try:
        tm.return_seat("T003")
        print("    [FAIL] 应该抛出 InvalidOperationError")
        all_passed = False
    except InvalidOperationError as e:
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
    
    print("\n  --- 测试创建订单信息不完整 ---")
    try:
        om2.create_order(
            train_number="T001",
            departure_station="",
            arrival_station="站B",
            travel_date=today,
            departure_time=time(8, 0),
            passenger_name="测试",
            id_number="123",
            seat_number="1号",
            price=100.0,
        )
        print("    [FAIL] 应该抛出 InvalidOrderError")
        all_passed = False
    except InvalidOrderError as e:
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
    
    train_t001 = tm.get_train_by_number("T001")
    print(f"    T001 当前余票: {train_t001.available_seats}")
    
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
        print(f"    异常信息: {e}")
    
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
        print(f"    [FAIL] 不应该阻止不同人购票: {e}")
        all_passed = False
    
    print("\n  --- 验证同一人可以购买不同车次 ---")
    try:
        tm.book_seat("T003")
        order3 = om.create_order(
            train_number="T003",
            departure_station="站A",
            arrival_station="站C",
            travel_date=today,
            departure_time=time(12, 0),
            passenger_name="张三",
            id_number="110101199001011234",
            seat_number="1号",
            price=150.0,
        )
        print(f"    张三购买T003成功，订单号: {order3.order_id}")
        print("    [OK] 同一人可以购买不同车次")
    except DuplicateBookingError as e:
        print(f"    [FAIL] 不应该阻止购买不同车次: {e}")
        all_passed = False
    
    print("\n  --- 验证退票后可以重新购买 ---")
    om.cancel_order(order1.order_id)
    tm.return_seat("T001")
    print(f"    取消订单 {order1.order_id}，状态: {order1.status}")
    
    try:
        tm.book_seat("T001")
        order4 = om.create_order(
            train_number="T001",
            departure_station="站A",
            arrival_station="站B",
            travel_date=today,
            departure_time=time(8, 0),
            passenger_name="张三",
            id_number="110101199001011234",
            seat_number="3号",
            price=100.0,
        )
        print(f"    张三重新购买T001成功，订单号: {order4.order_id}")
        print("    [OK] 退票后可以重新购买")
    except DuplicateBookingError as e:
        print(f"    [FAIL] 退票后应该可以重新购买: {e}")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 一人一车一票规则测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_configurable_train_data():
    print("\n" + "=" * 60)
    print("测试4: 可配置测试数据（避免硬编码）")
    print("=" * 60)
    
    today = date.today()
    
    test_data_1 = [
        ("TEST1", "X", "Y", today, time(9, 0), time(10, 0), 50.0, 10, 10),
    ]
    
    test_data_2 = [
        ("TEST2", "A", "B", today, time(10, 0), time(11, 0), 100.0, 5, 5),
        ("TEST3", "B", "C", today, time(11, 0), time(12, 0), 150.0, 3, 3),
    ]
    
    all_passed = True
    
    print("\n  --- 测试使用自定义数据集1 ---")
    tm1 = TrainManager(train_data=test_data_1)
    trains1 = tm1.get_all_trains()
    if len(trains1) == 1 and trains1[0].train_number == "TEST1":
        print(f"    [OK] 正确加载 {len(trains1)} 趟车次")
    else:
        print("    [FAIL] 数据加载错误")
        all_passed = False
    
    print("\n  --- 测试使用自定义数据集2 ---")
    tm2 = TrainManager(train_data=test_data_2)
    trains2 = tm2.get_all_trains()
    if len(trains2) == 2 and trains2[0].train_number == "TEST2":
        print(f"    [OK] 正确加载 {len(trains2)} 趟车次")
    else:
        print("    [FAIL] 数据加载错误")
        all_passed = False
    
    print("\n  --- 测试使用默认数据（不传入参数） ---")
    tm_default = TrainManager()
    trains_default = tm_default.get_all_trains()
    if len(trains_default) >= 10:
        print(f"    [OK] 正确加载默认 {len(trains_default)} 趟车次")
    else:
        print(f"    [FAIL] 默认车次数量不足: {len(trains_default)}")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 可配置数据测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def test_full_normal_flow():
    print("\n" + "=" * 60)
    print("测试5: 正常购票退票流程")
    print("=" * 60)
    
    tm = TrainManager(train_data=create_test_train_data())
    om = OrderManager()
    today = date.today()
    
    all_passed = True
    
    train = tm.get_train_by_number("T001")
    original_seats = train.available_seats
    print(f"\n  T001 原始余票: {original_seats}")
    
    print("\n  --- 购票流程 ---")
    tm.book_seat("T001")
    print(f"  扣减余票后: {train.available_seats}")
    
    order = om.create_order(
        train_number="T001",
        departure_station="站A",
        arrival_station="站B",
        travel_date=today,
        departure_time=time(8, 0),
        passenger_name="王五",
        id_number="123456789",
        seat_number="1号",
        price=100.0,
    )
    print(f"  创建订单成功: {order.order_id}")
    print(f"  订单状态: {order.status}")
    
    print("\n  --- 查询订单 ---")
    found_order = om.get_order_by_id(order.order_id)
    if found_order and found_order.passenger_name == "王五":
        print("  [OK] 按订单号查询成功")
    else:
        print("  [FAIL] 按订单号查询失败")
        all_passed = False
    
    orders_by_id = om.get_orders_by_passenger("123456789")
    if len(orders_by_id) == 1:
        print("  [OK] 按身份证查询成功")
    else:
        print("  [FAIL] 按身份证查询失败")
        all_passed = False
    
    print("\n  --- 退票流程 ---")
    om.cancel_order(order.order_id)
    print(f"  订单状态: {order.status}")
    
    tm.return_seat("T001")
    print(f"  返还余票后: {train.available_seats}")
    
    if train.available_seats == original_seats:
        print("  [OK] 余票恢复到原始值")
    else:
        print("  [FAIL] 余票未正确恢复")
        all_passed = False
    
    if all_passed:
        print("\n  [PASS] 正常流程测试通过")
    else:
        print("\n  [FAIL] 部分测试未通过")
    
    return all_passed


def main():
    print("\n" + "=" * 60)
    print("火车站购票系统 - 完整测试套件")
    print("=" * 60)
    
    results = []
    
    results.append(("无外部依赖", test_no_external_dependencies()))
    results.append(("边界情况", test_boundary_conditions()))
    results.append(("一人一车一票", test_one_person_one_ticket()))
    results.append(("可配置数据", test_configurable_train_data()))
    results.append(("正常流程", test_full_normal_flow()))
    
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
        print("所有测试通过！系统功能正常！")
    else:
        print("部分测试未通过，请检查代码！")
    print("=" * 60)


if __name__ == "__main__":
    main()
