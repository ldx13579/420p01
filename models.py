import json
from datetime import date, time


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
