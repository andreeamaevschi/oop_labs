from config import ConfigException
from cars import Passengers
from queues import CircularQueue, LinkedQueue, StackQueue
from services import Stats, ElectricStation, GasStation, PeopleDinner, RobotDinner, NoDining


class CarStation:
    def __init__(self, name, queue, fuel, dining, logger):
        self.name = name
        self.queue = queue
        self.fuel = fuel
        self.dining = dining
        self.logger = logger

    def canServe(self, car):
        if self.fuel.accepts(car.type) == False:
            return False
        if car.isDining:
            return self.dining.accepts(car.passengers)
        return True

    def isFull(self):
        return self.queue.isFull()

    def addCar(self, car):
        self.queue.enqueue(car)
        self.logger.trace(f"Car {car.id} added to the queue of station {self.name}")

    def serveCars(self):
        served = 0
        while self.queue.isEmpty() == False:
            car = self.queue.dequeue()
            if car.isDining:
                self.dining.serveDinner(car)
            else:
                Stats.notDining += 1
            if car.passengers == Passengers.PEOPLE:
                Stats.people += 1
            else:
                Stats.robots += 1
            self.fuel.refuel(car)
            served = served + 1
        Stats.served += served
        if served > 0:
            self.logger.info(f"Station {self.name} served {served} cars")
        return served


class StationFactory:
    def __init__(self, loggers):
        self.logger = loggers.create("StationFactory")
        self.stationLog = loggers.create("Station")
        self.fuelLog = loggers.create("Fuel")
        self.dinnerLog = loggers.create("Dinner")

    def create(self, name, line):
        words = line.split()
        if len(words) < 3:
            raise ConfigException(f"station.{name} needs a fuel, a restaurant and a queue, I got only: {line}")
        if words[0] == "ELECTRIC":
            fuel = ElectricStation(self.fuelLog)
        elif words[0] == "GAS":
            fuel = GasStation(self.fuelLog)
        else:
            raise ConfigException(f"station.{name} has unknown fuel {words[0]}")
        if words[1] == "PEOPLE":
            dining = PeopleDinner(self.dinnerLog)
        elif words[1] == "ROBOTS":
            dining = RobotDinner(self.dinnerLog)
        elif words[1] == "NONE":
            dining = NoDining()
        else:
            raise ConfigException(f"station.{name} has unknown restaurant {words[1]}")
        if words[2] == "circular":
            if len(words) < 4:
                raise ConfigException(f"station.{name} has a circular queue without a capacity")
            if words[3].isdigit() == False or int(words[3]) == 0:
                raise ConfigException(f"station.{name} has a bad capacity {words[3]}")
            queue = CircularQueue(int(words[3]))
        elif words[2] == "linked":
            queue = LinkedQueue()
        elif words[2] == "stacks":
            queue = StackQueue()
        else:
            raise ConfigException(f"station.{name} has unknown queue type {words[2]}")
        self.logger.info(f"Station {name} built: fuel {words[0]}, restaurant {words[1]}, queue {words[2]}")
        return CarStation(name, queue, fuel, dining, self.stationLog)


class NoStationException(Exception):
    pass


class Dispatcher:
    def __init__(self, stations, serveEvery, logger):
        self.stations = stations
        self.serveEvery = serveEvery
        self.logger = logger
        self.count = 0

    def dispatch(self, car):
        self.count = self.count + 1
        placed = False
        i = 0
        while i < len(self.stations) and placed == False:
            s = self.stations[i]
            if s.canServe(car):
                if s.isFull():
                    self.logger.warn(f"Station {s.name} is full, trying the next one for car {car.id}")
                else:
                    s.addCar(car)
                    placed = True
            i = i + 1
        if self.count % self.serveEvery == 0:
            self.serveAll()
        if placed == False:
            raise NoStationException(f"No station for {car}")

    def serveAll(self):
        for s in self.stations:
            s.serveCars()

    def finish(self):
        self.serveAll()
