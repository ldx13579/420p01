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

    def __repr__(self):
        return f"Order({self.order_id}, {self.train_number}, {self.status})"
