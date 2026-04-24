import json
import os
import random
import string
from datetime import date, time
from models import WaitlistItem, WaitlistStatus, SeatType


class WaitlistError(Exception):
    pass


class WaitlistNotFoundError(WaitlistError):
    pass


class AlreadyInWaitlistError(WaitlistError):
    pass


class WaitlistProcessedError(WaitlistError):
    pass


class WaitlistManager:
    def __init__(self, data_file=None, train_manager=None, order_manager=None):
        self.waitlist = []
        self.data_file = data_file
        self.train_manager = train_manager
        self.order_manager = order_manager
        self.next_position = 1
        
        if data_file and os.path.exists(data_file):
            self.load_from_file(data_file)

    def generate_waitlist_id(self):
        chars = string.ascii_uppercase + string.digits
        return 'W' + ''.join(random.choice(chars) for _ in range(7))

    def save_to_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        data = {
            'next_position': self.next_position,
            'waitlist': [item.to_dict() for item in self.waitlist]
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def load_from_file(self, filename=None):
        filepath = filename or self.data_file
        if not filepath:
            raise ValueError("未指定文件路径")
        
        if not os.path.exists(filepath):
            self.waitlist = []
            self.next_position = 1
            return True
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.next_position = data.get('next_position', 1)
        self.waitlist = []
        for item_data in data.get('waitlist', []):
            self.waitlist.append(WaitlistItem.from_dict(item_data))
        return True

    def _is_in_waitlist(self, id_number, train_number, seat_type):
        for item in self.waitlist:
            if (item.id_number == id_number and
                item.train_number == train_number and
                item.seat_type == seat_type and
                item.status == WaitlistStatus.PENDING):
                return True
        return False

    def add_to_waitlist(
        self,
        train_number,
        seat_type,
        passenger_name,
        id_number,
    ):
        if self.train_manager:
            train = self.train_manager.get_train_by_number(train_number)
            if train is None:
                raise WaitlistError(f"车次 {train_number} 不存在")
            
            if train.has_available_seats(seat_type):
                raise WaitlistError(f"车次 {train_number} 有余票，无需候补")

        if self._is_in_waitlist(id_number, train_number, seat_type):
            raise AlreadyInWaitlistError(
                f"乘客 {passenger_name} 已在 {train_number} 次列车候补队列中"
            )

        waitlist_id = self.generate_waitlist_id()
        position = self.next_position
        self.next_position += 1

        item = WaitlistItem(
            waitlist_id=waitlist_id,
            train_number=train_number,
            seat_type=seat_type,
            passenger_name=passenger_name,
            id_number=id_number,
            position=position,
            status=WaitlistStatus.PENDING,
        )
        
        self.waitlist.append(item)
        
        if self.data_file:
            self.save_to_file()
        
        return item

    def get_waitlist_by_id(self, waitlist_id):
        if not waitlist_id:
            return None
        for item in self.waitlist:
            if item.waitlist_id == waitlist_id:
                return item
        return None

    def get_waitlist_by_passenger(self, id_number):
        return [item for item in self.waitlist if item.id_number == id_number]

    def get_pending_waitlist(self, train_number=None, seat_type=None):
        results = [item for item in self.waitlist if item.status == WaitlistStatus.PENDING]
        
        if train_number:
            results = [item for item in results if item.train_number == train_number]
        if seat_type:
            results = [item for item in results if item.seat_type == seat_type]
        
        results.sort(key=lambda x: x.position)
        return results

    def cancel_waitlist(self, waitlist_id):
        item = self.get_waitlist_by_id(waitlist_id)
        
        if item is None:
            raise WaitlistNotFoundError(f"候补记录 {waitlist_id} 不存在")
        
        if item.status != WaitlistStatus.PENDING:
            raise WaitlistProcessedError(f"候补记录 {waitlist_id} 已处理，无法取消")
        
        item.status = WaitlistStatus.CANCELLED
        
        if self.data_file:
            self.save_to_file()
        
        return True

    def process_waitlist(self, train_number, seat_type, max_count=1):
        if not self.train_manager or not self.order_manager:
            raise WaitlistError("需要配置 TrainManager 和 OrderManager 才能处理候补")

        train = self.train_manager.get_train_by_number(train_number)
        if train is None:
            raise WaitlistError(f"车次 {train_number} 不存在")

        pending = self.get_pending_waitlist(train_number, seat_type)
        if not pending:
            return [], "没有待处理的候补记录"

        processed = []
        notifications = []

        for item in pending:
            if len(processed) >= max_count:
                break

            if not train.has_available_seats(seat_type):
                break

            available_seats = train.get_available_seats(seat_type)
            if not available_seats:
                break

            selected_seat = available_seats[0]
            
            try:
                self.train_manager.lock_seat(train_number, selected_seat.seat_number)
            except Exception:
                continue

            try:
                price = train.get_price(seat_type)
                
                order = self.order_manager.create_order(
                    train_number=train_number,
                    departure_station=train.departure_station,
                    arrival_station=train.arrival_station,
                    travel_date=train.travel_date,
                    departure_time=train.departure_time,
                    passenger_name=item.passenger_name,
                    id_number=item.id_number,
                    seat_number=selected_seat.seat_number,
                    seat_type=seat_type,
                    price=price,
                )

                self.train_manager.occupy_seat(train_number, selected_seat.seat_number)

                item.status = WaitlistStatus.SUCCESS
                item.associated_order_id = order.order_id

                processed.append(item)
                notifications.append({
                    'waitlist_id': item.waitlist_id,
                    'passenger_name': item.passenger_name,
                    'order_id': order.order_id,
                    'train_number': train_number,
                    'seat_number': selected_seat.seat_number,
                    'seat_type': seat_type.value,
                    'price': price,
                    'message': f"候补成功！您已获得 {train_number} 次列车 {selected_seat.seat_number} 座位"
                })

            except Exception as e:
                self.train_manager.unlock_seat(train_number, selected_seat.seat_number)
                continue

        if self.data_file:
            self.save_to_file()

        return processed, notifications

    def get_waitlist_status(self, waitlist_id):
        item = self.get_waitlist_by_id(waitlist_id)
        if item is None:
            return None

        pending_ahead = 0
        for pending_item in self.get_pending_waitlist(item.train_number, item.seat_type):
            if pending_item.position < item.position:
                pending_ahead += 1

        return {
            'waitlist_id': item.waitlist_id,
            'train_number': item.train_number,
            'seat_type': item.seat_type.value,
            'passenger_name': item.passenger_name,
            'position': item.position,
            'status': item.status.value,
            'pending_ahead': pending_ahead,
            'associated_order_id': item.associated_order_id,
        }

    def get_all_waitlist(self):
        return self.waitlist.copy()
