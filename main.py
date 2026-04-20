import os
from datetime import date, datetime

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


class TrainTicketSystem:
    def __init__(self):
        self.train_manager = TrainManager()
        self.order_manager = OrderManager()
        self.current_user_id = None
        self.current_user_name = None

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title):
        print("=" * 60)
        print(f"{title:^60}")
        print("=" * 60)

    def print_menu(self, options):
        for i, option in enumerate(options, 1):
            print(f"{i}. {option}")
        print("0. 返回")
        print("-" * 60)

    def get_choice(self, max_choice):
        while True:
            try:
                choice = int(input("请选择: "))
                if 0 <= choice <= max_choice:
                    return choice
                print("输入无效，请重新选择。")
            except ValueError:
                print("请输入数字！")

    def display_trains(self, trains):
        if not trains:
            print("暂无符合条件的车次。")
            return

        print(f"{'序号':<4}{'车次号':<10}{'出发站':<10}{'到达站':<10}{'日期':<12}"
              f"{'出发时间':<10}{'到达时间':<10}{'票价':<10}{'余票':<6}")
        print("-" * 100)
        for i, train in enumerate(trains, 1):
            print(f"{i:<4}{train.train_number:<10}{train.departure_station:<10}{train.arrival_station:<10}"
                  f"{train.travel_date:<12}{train.departure_time.strftime('%H:%M'):<10}"
                  f"{train.arrival_time.strftime('%H:%M'):<10}¥{train.price:<9.0f}{train.available_seats:<6}")

    def display_order(self, order):
        print("\n" + "=" * 60)
        print(f"{'订单详情':^60}")
        print("=" * 60)
        print(f"订单号: {order.order_id}")
        print(f"车次号: {order.train_number}")
        print(f"出发站: {order.departure_station}")
        print(f"到达站: {order.arrival_station}")
        print(f"日期: {order.travel_date}")
        print(f"出发时间: {order.departure_time.strftime('%H:%M')}")
        print(f"乘客姓名: {order.passenger_name}")
        print(f"身份证号: {order.id_number}")
        print(f"座位号: {order.seat_number}")
        print(f"票价: ¥{order.price:.0f}")
        print(f"订单状态: {order.status}")
        print("=" * 60 + "\n")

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
        self.display_trains(trains)
        input("\n按回车继续...")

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
        self.display_trains(trains)

        try:
            choice = int(input("\n请选择车次序号: ")) - 1
            if choice < 0 or choice >= len(trains):
                print("选择无效！")
                input("按回车继续...")
                return
        except ValueError:
            print("请输入数字！")
            input("按回车继续...")
            return

        selected_train = trains[choice]

        if selected_train.available_seats <= 0:
            print("\n余票不足，无法购票！")
            input("按回车继续...")
            return

        print(f"\n您选择了: {selected_train.train_number} 次列车")
        print(f"从 {selected_train.departure_station} 到 {selected_train.arrival_station}")
        print(f"出发时间: {selected_train.travel_date} {selected_train.departure_time.strftime('%H:%M')}")
        print(f"票价: ¥{selected_train.price:.0f}")

        passenger_name = input("\n请输入乘客姓名: ").strip()
        id_number = input("请输入身份证号: ").strip()

        if not passenger_name or not id_number:
            print("乘客信息不能为空！")
            input("按回车继续...")
            return

        confirm = input(f"\n确认购买？票价 ¥{selected_train.price:.0f} (y/n): ").strip().lower()
        if confirm != 'y':
            print("已取消购票。")
            input("按回车继续...")
            return

        try:
            self.train_manager.book_seat(selected_train.train_number)
        except NoSeatsAvailableError as e:
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return
        except TrainNotFoundError as e:
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return

        updated_train = self.train_manager.get_train_by_number(selected_train.train_number)
        seat_number = f"{selected_train.total_seats - updated_train.available_seats}号"

        try:
            order = self.order_manager.create_order(
                train_number=selected_train.train_number,
                departure_station=selected_train.departure_station,
                arrival_station=selected_train.arrival_station,
                travel_date=selected_train.travel_date,
                departure_time=selected_train.departure_time,
                passenger_name=passenger_name,
                id_number=id_number,
                seat_number=seat_number,
                price=selected_train.price,
            )
        except DuplicateBookingError as e:
            self.train_manager.return_seat(selected_train.train_number)
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return
        except InvalidOrderError as e:
            self.train_manager.return_seat(selected_train.train_number)
            print(f"\n购票失败: {e}")
            input("按回车继续...")
            return

        print("\n购票成功！")
        self.display_order(order)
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

        if order.status == "已退票":
            print("该订单已退票！")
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

        try:
            self.train_manager.return_seat(order.train_number)
        except (TrainNotFoundError, InvalidOperationError) as e:
            print(f"\n退票成功，但余票返还异常: {e}")
            input("按回车继续...")
            return

        print("\n退票成功！票款将原路返回。")
        input("按回车继续...")

    def view_all_trains(self):
        self.print_header("全部车次")
        trains = self.train_manager.get_all_trains()
        self.display_trains(trains)
        input("\n按回车继续...")

    def run(self):
        while True:
            self.clear_screen()
            self.print_header("火车站购票系统")
            self.print_menu([
                "查询车次",
                "购买车票",
                "我的订单",
                "退票",
                "查看全部车次",
            ])

            choice = self.get_choice(5)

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
                self.view_all_trains()


def main():
    system = TrainTicketSystem()
    system.run()


if __name__ == "__main__":
    main()
