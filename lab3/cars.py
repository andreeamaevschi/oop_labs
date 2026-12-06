import json
from abc import ABC, abstractmethod
from enum import Enum


class CarType(Enum):
    ELECTRIC = 1
    GAS = 2


class Passengers(Enum):
    PEOPLE = 1
    ROBOTS = 2


class InvalidCarException(Exception):
    pass


class Car:
    def __init__(self, id, type, passengers, isDining, consumption):
        self.id = id
        self.type = type
        self.passengers = passengers
        self.isDining = isDining
        self.consumption = consumption

    def __str__(self):
        return f"car {self.id} ({self.type.name}, {self.passengers.name}, dining {self.isDining}, consumption {self.consumption})"


def makeCar(id, typeName, passengersName, isDining, consumption):
    type = None
    for t in CarType:
        if t.name == typeName:
            type = t
    if type == None:
        raise InvalidCarException(f"car {id}: unknown type {typeName}")
    if passengersName == None or passengersName == "null":
        raise InvalidCarException(f"car {id}: no passengers")
    passengers = None
    for p in Passengers:
        if p.name == passengersName:
            passengers = p
    if passengers == None:
        raise InvalidCarException(f"car {id}: unknown passengers {passengersName}")
    if consumption < 0:
        raise InvalidCarException(f"car {id}: negative consumption {consumption}")
    return Car(id, type, passengers, isDining, consumption)


class CarReader(ABC):
    @abstractmethod
    def readAll(self):
        pass


class LinesCarReader(CarReader):
    def __init__(self, path, logger):
        self.path = path
        self.logger = logger
        self.total = 0
        self.rejected = 0

    def parse(self, line):
        words = line.split()
        id = words[0]
        if len(words) != 5:
            raise InvalidCarException(f"car {id}: expected 5 fields, got {len(words)}")
        if words[3] == "true":
            isDining = True
        elif words[3] == "false":
            isDining = False
        else:
            raise InvalidCarException(f"car {id}: isDining must be true or false, not {words[3]}")
        try:
            consumption = int(words[4])
        except ValueError:
            raise InvalidCarException(f"car {id}: consumption {words[4]} is not a number")
        return makeCar(int(id), words[1], words[2], isDining, consumption)

    def readAll(self):
        cars = []
        f = open(self.path)
        lines = f.readlines()
        f.close()
        for line in lines:
            if line.strip() == "":
                continue
            self.total = self.total + 1
            try:
                car = self.parse(line)
                cars.append(car)
                self.logger.trace(f"Read {car}")
            except InvalidCarException as e:
                self.rejected = self.rejected + 1
                self.logger.error(f"Car rejected, {e}")
        return cars


class JsonCarReader(CarReader):
    def __init__(self, path, logger):
        self.path = path
        self.logger = logger
        self.total = 0
        self.rejected = 0

    def parse(self, item):
        id = item.get("id")
        for key in ["type", "passengers", "isDining", "consumption"]:
            if key not in item:
                raise InvalidCarException(f"car {id}: the field {key} is missing")
        if type(item["isDining"]) != bool:
            raise InvalidCarException(f"car {id}: isDining must be true or false, not {item['isDining']}")
        if type(item["consumption"]) != int:
            raise InvalidCarException(f"car {id}: consumption {item['consumption']} is not a number")
        return makeCar(id, item["type"], item["passengers"], item["isDining"], item["consumption"])

    def readAll(self):
        cars = []
        f = open(self.path)
        data = json.load(f)
        f.close()
        for item in data:
            self.total = self.total + 1
            try:
                car = self.parse(item)
                cars.append(car)
                self.logger.trace(f"Read {car}")
            except InvalidCarException as e:
                self.rejected = self.rejected + 1
                self.logger.error(f"Car rejected, {e}")
        return cars
