# -*- coding: utf-8 -*-
import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from datetime import date, time
from train_manager import TrainManager
from order_manager import OrderManager
from models import Train, Order


def test_train_manager():
    print("=" * 60)
    print("测试 TrainManager 模块")
    print("=" * 60)

    tm = TrainManager()

    print("\n1. 测试初始化车次数量:")
    trains = tm.get_all_trains()
    print(f"   预设车次数量: {len(trains)} (预期 >= 10)")
    assert len(trains) >= 10, "车次数量不足10趟"
    print("   [OK] 通过")

    print("\n2. 测试车次查询功能:")
    today = date.today()
    results = tm.search_trains(departure_station="北京南", travel_date=today)
    print(f"   北京南出发今日车次: {len(results)} 趟")
    for t in results:
        print(f"   - {t.train_number}: {t.departure_station}->{t.arrival_station} 余票:{t.available_seats}")
    print("   [OK] 通过")

    print("\n3. 测试余票扣减功能:")
    g1001 = tm.get_train_by_number("G1001")
    original_seats = g1001.available_seats
    print(f"   G1001 原始余票: {original_seats}")

    success = tm.book_seat("G1001")
    assert success, "购票失败"
    print(f"   购票后余票: {g1001.available_seats} (预期: {original_seats - 1})")
    assert g1001.available_seats == original_seats - 1, "余票扣减错误"
    print("   [OK] 通过")

    print("\n4. 测试余票返还功能:")
    success = tm.return_seat("G1001")
    assert success, "退票失败"
    print(f"   退票后余票: {g1001.available_seats} (预期: {original_seats})")
    assert g1001.available_seats == original_seats, "余票返还错误"
    print("   [OK] 通过")

    print("\n5. 测试获取所有车站:")
    stations = tm.get_all_stations()
    print(f"   所有车站: {stations}")
    assert len(stations) > 0, "没有车站信息"
    print("   [OK] 通过")


def test_order_manager():
    print("\n" + "=" * 60)
    print("测试 OrderManager 模块")
    print("=" * 60)

    om = OrderManager()

    print("\n1. 测试订单ID生成:")
    order_id = om.generate_order_id()
    print(f"   生成的订单ID: {order_id}")
    assert len(order_id) == 8, "订单ID长度错误"
    print("   [OK] 通过")

    print("\n2. 测试创建订单:")
    order = om.create_order(
        train_number="G1001",
        departure_station="北京南",
        arrival_station="上海虹桥",
        travel_date=date.today(),
        departure_time=time(7, 0),
        passenger_name="张三",
        id_number="110101199001011234",
        seat_number="12A",
        price=553.0,
    )
    print(f"   创建订单成功: 订单号={order.order_id}, 状态={order.status}")
    assert order.status == "已支付", "订单状态错误"
    print("   [OK] 通过")

    print("\n3. 测试查询订单:")
    found = om.get_order_by_id(order.order_id)
    assert found is not None, "未找到订单"
    print(f"   按订单号查询成功: {found.passenger_name}")

    orders = om.get_orders_by_passenger("110101199001011234")
    assert len(orders) == 1, "按身份证查询失败"
    print(f"   按身份证查询成功: 找到 {len(orders)} 个订单")
    print("   [OK] 通过")

    print("\n4. 测试取消订单:")
    success = om.cancel_order(order.order_id)
    assert success, "取消订单失败"
    assert order.status == "已退票", "订单状态未更新"
    print(f"   取消订单成功: 状态={order.status}")
    print("   [OK] 通过")


def test_full_flow():
    print("\n" + "=" * 60)
    print("测试完整购票流程")
    print("=" * 60)

    tm = TrainManager()
    om = OrderManager()

    print("\n1. 查询车次:")
    today = date.today()
    trains = tm.search_trains(departure_station="北京南", arrival_station="上海虹桥", travel_date=today)
    print(f"   找到 {len(trains)} 趟符合条件的车次")
    for t in trains:
        print(f"   - {t.train_number}: {t.departure_time} 余票:{t.available_seats} 票价:${t.price}")

    if not trains:
        print("   没有符合条件的车次，跳过后续测试")
        return

    selected_train = trains[0]
    print(f"\n2. 选择车次: {selected_train.train_number}")

    original_seats = selected_train.available_seats
    print(f"   原始余票: {original_seats}")

    print("\n3. 模拟购票:")
    if selected_train.available_seats > 0:
        success = tm.book_seat(selected_train.train_number)
        assert success, "购票失败"
        print(f"   购票成功，余票从 {original_seats} 变为 {selected_train.available_seats}")

        seat_number = f"{selected_train.total_seats - selected_train.available_seats}号"

        order = om.create_order(
            train_number=selected_train.train_number,
            departure_station=selected_train.departure_station,
            arrival_station=selected_train.arrival_station,
            travel_date=selected_train.travel_date,
            departure_time=selected_train.departure_time,
            passenger_name="测试用户",
            id_number="123456789012345678",
            seat_number=seat_number,
            price=selected_train.price,
        )

        print(f"\n4. 订单详情:")
        print(f"   订单号: {order.order_id}")
        print(f"   车次: {order.train_number}")
        print(f"   座位: {order.seat_number}")
        print(f"   票价: ${order.price}")
        print(f"   状态: {order.status}")
        print("   [OK] 购票流程完成")

        print("\n5. 模拟退票:")
        success = om.cancel_order(order.order_id)
        assert success, "退票失败"

        success = tm.return_seat(selected_train.train_number)
        assert success, "返还余票失败"

        print(f"   退票成功，余票从 {selected_train.available_seats} 变回 {original_seats}")
        print(f"   订单状态: {order.status}")
        print("   [OK] 退票流程完成")
    else:
        print("   余票不足，无法购票")


if __name__ == "__main__":
    try:
        test_train_manager()
        test_order_manager()
        test_full_flow()

        print("\n" + "=" * 60)
        print("所有测试通过！系统功能正常！")
        print("=" * 60)
    except AssertionError as e:
        print(f"\n测试失败: {e}")
    except Exception as e:
        print(f"\n发生错误: {e}")
        import traceback
        traceback.print_exc()
