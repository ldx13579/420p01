import os
from datetime import date, datetime

from models import Train, Order, SeatType, SeatPricing
from train_manager import (
    TrainManager, 
    TrainError, 
    TrainNotFoundError, 
    NoSeatsAvailableError,
    InvalidOperationError,
    SeatLockedError,
    SeatAlreadyOccupiedError
)
from order_manager import (
    OrderManager,
    OrderError,
    OrderNotFoundError,
    OrderAlreadyCancelledError,
    DuplicateBookingError,
    InvalidOrderError,
    ChangeNotAllowedError
)
from waitlist_manager import (
    WaitlistManager,
    WaitlistError,
    WaitlistNotFoundError,
    AlreadyInWaitlistError,
    WaitlistProcessedError
)


class TrainTicketSystem:
    def __init__(self):
        self.config_file = "config.json"
        
        SeatPricing.set_data_file(self.config_file)
        SeatPricing.load_from_file()
        
        self.train_manager = TrainManager()
        self.order_manager = OrderManager()
        self.waitlist_manager = WaitlistManager(
            train_manager=self.train_manager,
            order_manager=self.order_manager
        )
        self.current_user_id = None
        self.current_user_name = None

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title):
        print("=" * 70)
        print(f"{title:^70}")
        print("=" * 70)

    def print_menu(self, options):
        for i, option in enumerate(options, 1):
            print(f"{i}. {option}")
        print("0. 返回")
        print("-" * 70)

    def get_choice(self, max_choice):
        while True:
            try:
                choice = int(input("请选择: "))
                if 0 <= choice <= max_choice:
                    return choice
                print("输入无效，请重新选择。")
            except ValueError:
                print("请输入数字！")

    def display_train_info(self, train_info):
        print(f"\n{'='*70}")
        print(f"车次: {train_info['train_number']}")
        print(f"路线: {train_info['departure_station']} -> {train_info['arrival_station']}")
        print(f"日期: {train_info['travel_date']}")
        print(f"时间: {train_info['departure_time'].strftime('%H:%M')} - {train_info['arrival_time'].strftime('%H:%M')}")
        print(f"{'='*70}")
        print(f"{'座位类型':<10}{'余票':<8}{'票价':<10}")
        print("-" * 30)
        for seat_type, info in train_info['seats'].items():
            status = "有票" if info['available'] > 0 else "无票"
            print(f"{seat_type:<10}{info['available']:<8}¥{info['price']:<9}{status}")
        print(f"{'='*70}")

    def display_trains_with_seats(self, trains):
        if not trains:
            print("暂无符合条件的车次。")
            return []

        print(f"\n{'序号':<4}{'车次号':<10}{'出发站':<10}{'到达站':<10}{'日期':<12}"
              f"{'出发时间':<10}{'商务座':<10}{'一等座':<10}{'二等座':<10}")
        print("-" * 100)
        
        train_list = []
        for i, train in enumerate(trains, 1):
            info = self.train_manager.get_train_info(train.train_number)
            business = info['seats']['商务座']['available'] if info else 0
            first = info['seats']['一等座']['available'] if info else 0
            second = info['seats']['二等座']['available'] if info else 0
            
            train_list.append(train)
            print(f"{i:<4}{train.train_number:<10}{train.departure_station:<10}"
                  f"{train.arrival_station:<10}{train.travel_date:<12}"
                  f"{train.departure_time.strftime('%H:%M'):<10}"
                  f"{business:<10}{first:<10}{second:<10}")
        
        return train_list

    def select_seat_type(self):
        print("\n请选择座位类型:")
        print("  1. 商务座 (2.5倍票价)")
        print("  2. 一等座 (1.5倍票价)")
        print("  3. 二等座 (标准票价)")
        
        choice = self.get_choice(3)
        if choice == 1:
            return SeatType.BUSINESS
        elif choice == 2:
            return SeatType.FIRST
        elif choice == 3:
            return SeatType.SECOND
        return None

    def display_order(self, order):
        seat_type_str = order.seat_type.value if hasattr(order.seat_type, 'value') else str(order.seat_type)
        status_str = order.status.value if hasattr(order.status, 'value') else str(order.status)
        
        print("\n" + "=" * 70)
        print(f"{'订单详情':^70}")
        print("=" * 70)
        print(f"订单号: {order.order_id}")
        print(f"车次号: {order.train_number}")
        print(f"座位类型: {seat_type_str}")
        print(f"座位号: {order.seat_number}")
        print(f"出发站: {order.departure_station}")
        print(f"到达站: {order.arrival_station}")
        print(f"日期: {order.travel_date}")
        print(f"出发时间: {order.departure_time.strftime('%H:%M')}")
        print(f"乘客姓名: {order.passenger_name}")
        print(f"身份证号: {order.id_number}")
        print(f"票价: ¥{order.price:.0f}")
        print(f"订单状态: {status_str}")
        if order.original_order_id:
            print(f"原订单号: {order.original_order_id}")
        print("=" * 70 + "\n")

    def query_trains(self):
        self.print_header("车次查询")
        print("请输入查询条件（直接回车跳过该条件）:")

        stations = self.train_manager.get_all_stations()
        print(f"\n可用车站: {', '.join(stations)}")

        departure = input("\n出发站: ").strip() or None
        arrival = input("到达站: ").strip() or None

        date_str = input("日期 (YYYY-MM-DD，直接回车为今天): ").strip()
        travel_date = None
        if date_str:
            try:
                travel_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                print("日期格式错误！")
                input("按回车继续...")
                return
        else:
            travel_date = date.today()

        trains = self.train_manager.search_trains(departure, arrival, travel_date)
        print("\n查询结果:")
        self.display_trains_with_seats(trains)
        input("\n按回车继续...")

    def select_seat(self, train, seat_type):
        print(f"\n{'='*70}")
        print(f"座位选择 - {seat_type.value}")
        print(f"{'='*70}")
        
        print(self.train_manager.display_seat_map(train.train_number, seat_type))
        
        available_seats = self.train_manager.get_available_seats(train.train_number, seat_type)
        
        if not available_seats:
            print("\n该座位类型暂无可用座位。")
            return None
        
        print(f"\n可用座位数量: {len(available_seats)}")
        print("\n请选择座位方式:")
        print("  1. 自动分配座位")
        print("  2. 手动选择座位号")
        
        choice = self.get_choice(2)
        
        if choice == 1:
            selected = available_seats[0]
            print(f"\n系统自动分配: {selected.seat_number}")
            return selected
        elif choice == 2:
            print("\n可用座位:")
            for i, seat in enumerate(available_seats, 1):
                print(f"  {i}. {seat.seat_number}")
            
            try:
                seat_choice = int(input("\n请选择座位序号: ")) - 1
                if 0 <= seat_choice < len(available_seats):
                    return available_seats[seat_choice]
                else:
                    print("选择无效！")
                    return None
            except ValueError:
                print("请输入数字！")
                return None
        
        return None

    def book_ticket(self):
        self.print_header("购买车票")

        print("请输入查询条件选择车次:")
        departure = input("出发站: ").strip()
        arrival = input("到达站: ").strip()
        date_str = input("日期 (YYYY-MM-DD，直接回车为今天): ").strip()

        travel_date = date.today()
        if date_str:
            try:
                travel_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                print("日期格式错误！")
                input("按回车继续...")
                return

        trains = self.train_manager.search_trains(departure, arrival, travel_date)
        if not trains:
            print("未找到符合条件的车次！")
            input("按回车继续...")
            return

        print("\n可用车次:")
        train_list = self.display_trains_with_seats(trains)

        try:
            choice = int(input("\n请选择车次序号: ")) - 1
            if choice < 0 or choice >= len(train_list):
                print("选择无效！")
                input("按回车继续...")
                return
        except ValueError:
            print("请输入数字！")
            input("按回车继续...")
            return

        selected_train = train_list[choice]
        train_info = self.train_manager.get_train_info(selected_train.train_number)
        
        print(f"\n您选择了: {selected_train.train_number} 次列车")
        self.display_train_info(train_info)

        seat_type = self.select_seat_type()
        if seat_type is None:
            print("已取消购票。")
            input("按回车继续...")
            return

        seat_type_info = train_info['seats'].get(seat_type.value, {})
        if seat_type_info.get('available', 0) <= 0:
            print(f"\n{seat_type.value} 余票不足！")
            print("\n是否需要候补排队？(y/n)")
            waitlist_choice = input().strip().lower()
            if waitlist_choice == 'y':
                self.add_to_waitlist_flow(selected_train, seat_type)
            return

        price = seat_type_info.get('price', 0)
        print(f"\n{seat_type.value} 票价: ¥{price}")
        print(f"余票: {seat_type_info.get('available', 0)} 张")

        selected_seat = self.select_seat(selected_train, seat_type)
        if selected_seat is None:
            print("已取消购票。")
            input("按回车继续...")
            return

        print(f"\n您选择的座位: {selected_seat.seat_number}")

        passenger_name = input("\n请输入乘客姓名: ").strip()
        id_number = input("请输入身份证号: ").strip()

        if not passenger_name or not id_number:
            print("乘客信息不能为空！")
            input("按回车继续...")
            return

        confirm = input(f"\n确认购买？\n  车次: {selected_train.train_number}\n  座位: {selected_seat.seat_number} ({seat_type.value})\n  票价: ¥{price}\n\n确认 (y/n): ").strip().lower()
        if confirm != 'y':
            print("已取消购票。")
            input("按回车继续...")
            return

        try:
            self.train_manager.occupy_seat(selected_train.train_number, selected_seat.seat_number)
        except Exception as e:
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return

        try:
            order = self.order_manager.create_order(
                train_number=selected_train.train_number,
                departure_station=selected_train.departure_station,
                arrival_station=selected_train.arrival_station,
                travel_date=selected_train.travel_date,
                departure_time=selected_train.departure_time,
                passenger_name=passenger_name,
                id_number=id_number,
                seat_number=selected_seat.seat_number,
                seat_type=seat_type,
                price=price,
            )
        except DuplicateBookingError as e:
            self.train_manager.release_seat(selected_train.train_number, selected_seat.seat_number)
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return
        except InvalidOrderError as e:
            self.train_manager.release_seat(selected_train.train_number, selected_seat.seat_number)
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return

        print("\n购票成功！")
        self.display_order(order)
        input("按回车继续...")

    def add_to_waitlist_flow(self, train, seat_type):
        print(f"\n{'='*70}")
        print(f"候补排队登记")
        print(f"{'='*70}")
        print(f"车次: {train.train_number}")
        print(f"座位类型: {seat_type.value}")
        print(f"路线: {train.departure_station} -> {train.arrival_station}")
        print(f"日期: {train.travel_date}")

        passenger_name = input("\n请输入乘客姓名: ").strip()
        id_number = input("请输入身份证号: ").strip()

        if not passenger_name or not id_number:
            print("乘客信息不能为空！")
            input("按回车继续...")
            return

        try:
            waitlist_item = self.waitlist_manager.add_to_waitlist(
                train_number=train.train_number,
                seat_type=seat_type,
                passenger_name=passenger_name,
                id_number=id_number,
            )
            
            print(f"\n候补登记成功！")
            print(f"候补编号: {waitlist_item.waitlist_id}")
            print(f"排队位置: {waitlist_item.position}")
            print(f"当前状态: 排队中")
            print("\n当有乘客退票时，系统将按排队顺序自动为您购票。")
            
        except AlreadyInWaitlistError as e:
            print(f"\n候补失败: {e}")
        except WaitlistError as e:
            print(f"\n候补失败: {e}")

        input("按回车继续...")

    def view_orders(self):
        self.print_header("我的订单")

        id_number = input("请输入身份证号查询订单: ").strip()
        if not id_number:
            print("身份证号不能为空！")
            input("按回车继续...")
            return

        orders = self.order_manager.get_orders_by_passenger(id_number)
        if not orders:
            print("暂无订单记录。")
            input("按回车继续...")
            return

        print(f"\n找到 {len(orders)} 个订单:\n")
        for order in orders:
            self.display_order(order)

        input("按回车继续...")

    def refund_ticket(self):
        self.print_header("退票")

        order_id = input("请输入订单号: ").strip().upper()
        if not order_id:
            print("订单号不能为空！")
            input("按回车继续...")
            return

        order = self.order_manager.get_order_by_id(order_id)
        if not order:
            print("订单不存在！")
            input("按回车继续...")
            return

        self.display_order(order)

        confirm = input("\n确认退票？(y/n): ").strip().lower()
        if confirm != 'y':
            print("已取消退票。")
            input("按回车继续...")
            return

        try:
            self.order_manager.cancel_order(order_id)
        except OrderNotFoundError as e:
            print(f"\n退票失败: {e}")
            input("按回车继续...")
            return
        except OrderAlreadyCancelledError as e:
            print(f"\n退票失败: {e}")
            input("按回车继续...")
            return
        except ChangeNotAllowedError as e:
            print(f"\n退票失败: {e}")
            input("按回车继续...")
            return

        try:
            self.train_manager.release_seat(order.train_number, order.seat_number)
            
            processed, notifications = self.waitlist_manager.process_waitlist(
                train_number=order.train_number,
                seat_type=order.seat_type,
                max_count=1
            )
            
            if notifications:
                print("\n系统已自动为候补乘客购票:")
                for n in notifications:
                    print(f"  - {n['passenger_name']}: 订单号 {n['order_id']}, 座位 {n['seat_number']}")
                    
        except Exception as e:
            print(f"\n退票成功，但余票返还异常: {e}")
            input("按回车继续...")
            return

        print(f"\n退票成功！票款 ¥{order.price:.0f} 将原路返回。")
        input("按回车继续...")

    def change_ticket(self):
        self.print_header("订单改签")

        order_id = input("请输入订单号: ").strip().upper()
        if not order_id:
            print("订单号不能为空！")
            input("按回车继续...")
            return

        order = self.order_manager.get_order_by_id(order_id)
        if not order:
            print("订单不存在！")
            input("按回车继续...")
            return

        can_change, reason = self.order_manager.can_change_order(order_id)
        if not can_change:
            print(f"\n无法改签: {reason}")
            input("按回车继续...")
            return

        print("\n原订单信息:")
        self.display_order(order)

        print("\n请输入新的行程信息:")
        new_departure = input("新出发站 (直接回车保持原站): ").strip() or order.departure_station
        new_arrival = input("新到达站 (直接回车保持原站): ").strip() or order.arrival_station
        
        date_str = input(f"新日期 (YYYY-MM-DD，直接回车保持原日期 {order.travel_date}): ").strip()
        new_travel_date = order.travel_date
        if date_str:
            try:
                new_travel_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                print("日期格式错误！")
                input("按回车继续...")
                return

        trains = self.train_manager.search_trains(new_departure, new_arrival, new_travel_date)
        if not trains:
            print("未找到符合条件的新车次！")
            input("按回车继续...")
            return

        print("\n可用新车次:")
        train_list = self.display_trains_with_seats(trains)

        try:
            choice = int(input("\n请选择新车次序号: ")) - 1
            if choice < 0 or choice >= len(train_list):
                print("选择无效！")
                input("按回车继续...")
                return
        except ValueError:
            print("请输入数字！")
            input("按回车继续...")
            return

        new_train = train_list[choice]
        train_info = self.train_manager.get_train_info(new_train.train_number)
        
        print(f"\n您选择了新车次: {new_train.train_number}")
        self.display_train_info(train_info)

        new_seat_type = self.select_seat_type()
        if new_seat_type is None:
            print("已取消改签。")
            input("按回车继续...")
            return

        seat_type_info = train_info['seats'].get(new_seat_type.value, {})
        if seat_type_info.get('available', 0) <= 0:
            print(f"\n{new_seat_type.value} 余票不足，无法改签！")
            input("按回车继续...")
            return

        new_price = seat_type_info.get('price', 0)
        price_info = self.order_manager.calculate_price_difference(order.price, new_price)
        
        print(f"\n票价信息:")
        print(f"  原票价: ¥{price_info['original_price']}")
        print(f"  新票价: ¥{price_info['new_price']}")
        if price_info['is_refund']:
            print(f"  差价: 退还 ¥{price_info['refund_amount']}")
        elif price_info['is_additional']:
            print(f"  差价: 需补 ¥{price_info['additional_amount']}")
        else:
            print(f"  差价: 无")

        new_seat = self.select_seat(new_train, new_seat_type)
        if new_seat is None:
            print("已取消改签。")
            input("按回车继续...")
            return

        confirm = input(f"\n确认改签？\n  新车次: {new_train.train_number}\n  新座位: {new_seat.seat_number} ({new_seat_type.value})\n\n确认 (y/n): ").strip().lower()
        if confirm != 'y':
            print("已取消改签。")
            input("按回车继续...")
            return

        try:
            self.train_manager.lock_seat(new_train.train_number, new_seat.seat_number)
        except Exception as e:
            print(f"\n改签失败: 无法锁定新座位 - {e}")
            input("按回车继续...")
            return

        change_success = False
        try:
            result = self.order_manager.change_order(
                original_order_id=order_id,
                new_train_number=new_train.train_number,
                new_departure_station=new_train.departure_station,
                new_arrival_station=new_train.arrival_station,
                new_travel_date=new_train.travel_date,
                new_departure_time=new_train.departure_time,
                new_seat_number=new_seat.seat_number,
                new_seat_type=new_seat_type,
                new_price=new_price,
            )

            self.train_manager.occupy_seat(new_train.train_number, new_seat.seat_number)

            self.train_manager.release_seat(order.train_number, order.seat_number)

            change_success = True

            processed, notifications = self.waitlist_manager.process_waitlist(
                train_number=order.train_number,
                seat_type=order.seat_type,
                max_count=1
            )

            print("\n改签成功！")
            print(f"\n原订单信息:")
            self.display_order(result['original_order'])
            print(f"\n新订单信息:")
            self.display_order(result['new_order'])

            price_info = result['price_info']
            if price_info['is_refund']:
                print(f"\n差价退还: ¥{price_info['refund_amount']}")
            elif price_info['is_additional']:
                print(f"\n需补差价: ¥{price_info['additional_amount']}")

            if notifications:
                print("\n系统已自动为候补乘客购票:")
                for n in notifications:
                    print(f"  - {n['passenger_name']}: 订单号 {n['order_id']}")

        except Exception as e:
            if not change_success:
                self.train_manager.unlock_seat(new_train.train_number, new_seat.seat_number)
            print(f"\n改签失败: {e}")

        input("按回车继续...")

    def view_waitlist(self):
        self.print_header("我的候补记录")

        id_number = input("请输入身份证号查询候补记录: ").strip()
        if not id_number:
            print("身份证号不能为空！")
            input("按回车继续...")
            return

        waitlist_items = self.waitlist_manager.get_waitlist_by_passenger(id_number)
        if not waitlist_items:
            print("暂无候补记录。")
            input("按回车继续...")
            return

        print(f"\n找到 {len(waitlist_items)} 条候补记录:\n")
        for item in waitlist_items:
            status = self.waitlist_manager.get_waitlist_status(item.waitlist_id)
            if status:
                print("=" * 70)
                print(f"候补编号: {status['waitlist_id']}")
                print(f"车次: {status['train_number']}")
                print(f"座位类型: {status['seat_type']}")
                print(f"排队位置: {status['position']}")
                print(f"当前状态: {status['status']}")
                print(f"前面还有: {status['pending_ahead']} 人")
                if status['associated_order_id']:
                    print(f"关联订单: {status['associated_order_id']}")
                print("=" * 70)

        input("按回车继续...")

    def cancel_waitlist(self):
        self.print_header("取消候补")

        waitlist_id = input("请输入候补编号: ").strip().upper()
        if not waitlist_id:
            print("候补编号不能为空！")
            input("按回车继续...")
            return

        try:
            self.waitlist_manager.cancel_waitlist(waitlist_id)
            print(f"\n候补 {waitlist_id} 已取消。")
        except WaitlistNotFoundError as e:
            print(f"\n取消失败: {e}")
        except WaitlistProcessedError as e:
            print(f"\n取消失败: {e}")

        input("按回车继续...")

    def view_all_trains(self):
        self.print_header("全部车次")
        trains = self.train_manager.get_all_trains()
        self.display_trains_with_seats(trains)
        input("\n按回车继续...")

    def run(self):
        while True:
            self.clear_screen()
            self.print_header("火车站购票系统 v2.0")
            self.print_menu([
                "查询车次",
                "购买车票",
                "我的订单",
                "退票",
                "订单改签",
                "我的候补记录",
                "取消候补",
                "查看全部车次",
            ])

            choice = self.get_choice(8)

            if choice == 0:
                print("感谢使用，再见！")
                break
            elif choice == 1:
                self.query_trains()
            elif choice == 2:
                self.book_ticket()
            elif choice == 3:
                self.view_orders()
            elif choice == 4:
                self.refund_ticket()
            elif choice == 5:
                self.change_ticket()
            elif choice == 6:
                self.view_waitlist()
            elif choice == 7:
                self.cancel_waitlist()
            elif choice == 8:
                self.view_all_trains()


def main():
    system = TrainTicketSystem()
    system.run()


if __name__ == "__main__":
    main()
