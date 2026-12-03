import sys
import os
import json
import random
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum
from typing import Generic, TypeVar


class LogLevel(Enum):
    TRACE = 1
    INFO = 2
    WARN = 3
    ERROR = 4


class ConfigException(Exception):
    pass


class Sink(ABC):
    @abstractmethod
    def write(self, line):
        pass


class ConsoleSink(Sink):
    def write(self, line):
        print(line)


class FileSink(Sink):
    def __init__(self, path):
        self.path = path

    def write(self, line):
        f = open(self.path, "a")
        f.write(line + "\n")
        f.close()


class MultiSink(Sink):
    def __init__(self, sinks):
        self.sinks = sinks

    def write(self, line):
        for s in self.sinks:
            s.write(line)


class Formatter(ABC):
    @abstractmethod
    def format(self, level, name, message):
        pass


class PatternFormatter(Formatter):
    random_messages = {
        LogLevel.TRACE: ["Checking the next step", "Still working", "Looking closer"],
        LogLevel.INFO: ["Operation completed", "Everything looks good", "Here is your result"],
        LogLevel.WARN: ["Be careful", "This looks strange", "Something is not right"],
        LogLevel.ERROR: ["Something went wrong", "This did not work", "Please check the input"],
    }

    def __init__(self, pattern="[%t] [%l] %n: %m"):
        self.__pattern = pattern

    def format(self, level, name, message):
        line = self.__pattern
        line = line.replace("%t", datetime.now().strftime("%H:%M:%S"))
        line = line.replace("%l", level.name)
        line = line.replace("%n", name)
        line = line.replace("%r", random.choice(PatternFormatter.random_messages[level]))
        line = line.replace("%m", message)
        return line


class JsonFormatter(Formatter):
    def format(self, level, name, message):
        data = {}
        data["time"] = datetime.now().strftime("%H:%M:%S")
        data["level"] = level.name
        data["logger"] = name
        data["message"] = message
        return json.dumps(data)


class Logger:
    def __init__(self, name, formatter, sink, level=LogLevel.INFO):
        self.__name = name
        self.__formatter = formatter
        self.__sink = sink
        self.__level = level

    def log(self, msg_level, message):
        if msg_level.value < self.__level.value:
            return
        line = self.__formatter.format(msg_level, self.__name, message)
        self.__sink.write(line)

    def trace(self, message):
        self.log(LogLevel.TRACE, message)

    def info(self, message):
        self.log(LogLevel.INFO, message)

    def warn(self, message):
        self.log(LogLevel.WARN, message)

    def error(self, message):
        self.log(LogLevel.ERROR, message)


def test_logger():
    print("Logger tests")
    app = Logger("App", PatternFormatter(), ConsoleSink())
    app.info("This is an info message")
    app.trace("This trace is hidden")
    loud = Logger("Loud", PatternFormatter(), ConsoleSink(), LogLevel.TRACE)
    loud.trace("This logger has its own level so the trace is printed")


def testSinks():
    print("Sink tests")
    formatter = PatternFormatter("[%t] [%l] %n: %m")
    both = MultiSink([ConsoleSink(), FileSink("app.log")])
    logger = Logger("Main", formatter, both)
    logger.info("Hello")
    logger.warn("This line is on the screen and in app.log")
    onlyFile = Logger("Quiet", formatter, FileSink("app.log"))
    onlyFile.info("This line is only in app.log")
    multi = MultiSink([both, FileSink("second.log")])
    Logger("Multi", formatter, multi).info("A MultiSink inside a MultiSink")


def testFormatters():
    print("Formatter tests")
    f1 = PatternFormatter()
    f2 = PatternFormatter("[%l] %m")
    f3 = JsonFormatter()
    print(f1.format(LogLevel.INFO, "Dispatcher", "Car 7 added"))
    print(f2.format(LogLevel.ERROR, "Dispatcher", "No station for car 7"))
    print(f3.format(LogLevel.ERROR, "Dispatcher", "No station for car 7"))
    print(f3.format(LogLevel.WARN, "Reader", 'The message has a " inside'))
    formatters = [f1, f2, f3]
    for f in formatters:
        logger = Logger("Poly", f, ConsoleSink())
        logger.info("Same logger code, different formatter")


class Config:
    def __init__(self):
        self.values = {}

    @staticmethod
    def load(path):
        config = Config()
        f = open(path)
        lines = f.readlines()
        f.close()
        for line in lines:
            line = line.strip()
            if line == "" or line.startswith("#"):
                continue
            if "=" not in line:
                raise ConfigException(f"this line has no = sign: {line}")
            parts = line.split("=", 1)
            config.values[parts[0].strip()] = parts[1].strip()
        return config

    def get(self, key):
        if key in self.values:
            return self.values[key]
        return None

    def getOr(self, key, defaultValue):
        value = self.get(key)
        if value == None:
            return defaultValue
        return value

    def __getitem__(self, key):
        return self.get(key)

    def keys(self):
        return list(self.values.keys())


def testConfig():
    print("Config tests")
    config = Config.load("stations-good.conf")
    print(config.get("log.level"))
    print(config["log.pattern"])
    print(config["log.nothing"])
    print(config.getOr("log.nothing", "my default"))
    print(config.keys())


class LoggerFactory:
    def __init__(self, config):
        self.config = config
        self.warnings = []
        self.level = self.makeLevel()
        self.formatter = self.makeFormatter()
        self.sink = self.makeSink()
        log = self.create("LoggerFactory")
        for w in self.warnings:
            log.warn(w)

    def readKey(self, key, defaultValue):
        if self.config[key] == None:
            self.warnings.append(f"{key} is missing, using the default {defaultValue}")
        return self.config.getOr(key, defaultValue)

    def makeLevel(self):
        name = self.readKey("log.level", "INFO")
        for l in LogLevel:
            if l.name == name:
                return l
        raise ConfigException(f"log.level = {name} is not a level, it can be TRACE, INFO, WARN or ERROR")

    def makeFormatter(self):
        kind = self.readKey("log.format", "pattern")
        if kind == "pattern":
            return PatternFormatter(self.readKey("log.pattern", "[%t] [%l] %n: %m"))
        elif kind == "json":
            return JsonFormatter()
        raise ConfigException(f"log.format = {kind} is not a format, it can be pattern or json")

    def makeSink(self):
        names = self.readKey("log.sinks", "console").split(",")
        sinks = []
        for name in names:
            name = name.strip()
            if name == "console":
                sinks.append(ConsoleSink())
            elif name == "file":
                sinks.append(FileSink(self.readKey("log.file", "app.log")))
            else:
                raise ConfigException(f"log.sinks has {name}, I only know console and file")
        if len(sinks) == 1:
            return sinks[0]
        return MultiSink(sinks)

    def create(self, name):
        return Logger(name, self.formatter, self.sink, self.level)


def testFactory():
    print("LoggerFactory tests")
    config = Config.load("stations-good.conf")
    factory = LoggerFactory(config)
    logger = factory.create("Dispatcher")
    logger.info("This logger was built from the config file")
    logger.trace("The level in the file is INFO so this is hidden")
    bad = Config()
    bad.values["log.level"] = "LOUD"
    try:
        LoggerFactory(bad)
    except ConfigException as e:
        print("ConfigException:", e)
    bad.values["log.level"] = "INFO"
    bad.values["log.sinks"] = "console, slack"
    try:
        LoggerFactory(bad)
    except ConfigException as e:
        print("ConfigException:", e)
    empty = Config()
    LoggerFactory(empty).create("Empty").info("All the log keys are missing but it still works")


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


def makeTestLogger(name):
    return Logger(name, PatternFormatter("[%l] %n: %m"), ConsoleSink(), LogLevel.TRACE)


def testReaders():
    print("Reader tests")
    reader = LinesCarReader("cars.txt", makeTestLogger("Reader"))
    cars = reader.readAll()
    print("total", reader.total, "good", len(cars), "rejected", reader.rejected)
    reader = JsonCarReader("cars.json", makeTestLogger("JsonReader"))
    cars = reader.readAll()
    print("total", reader.total, "good", len(cars), "rejected", reader.rejected)


T = TypeVar("T")


class QueueFullException(Exception):
    pass


class QueueEmptyException(Exception):
    pass


class Queue(ABC, Generic[T]):
    @abstractmethod
    def enqueue(self, item: T):
        pass

    @abstractmethod
    def dequeue(self) -> T:
        pass

    @abstractmethod
    def size(self) -> int:
        pass

    @abstractmethod
    def isEmpty(self) -> bool:
        pass

    def isFull(self) -> bool:
        return False


class CircularQueue(Queue[T]):
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = [None] * capacity
        self.head = 0
        self.count = 0

    def enqueue(self, item: T):
        if self.isFull():
            raise QueueFullException(f"the queue is full, capacity is {self.capacity}")
        tail = (self.head + self.count) % self.capacity
        self.items[tail] = item
        self.count = self.count + 1

    def dequeue(self) -> T:
        if self.isEmpty():
            raise QueueEmptyException("the queue is empty")
        item = self.items[self.head]
        self.items[self.head] = None
        self.head = (self.head + 1) % self.capacity
        self.count = self.count - 1
        return item

    def size(self) -> int:
        return self.count

    def isEmpty(self) -> bool:
        return self.count == 0

    def isFull(self) -> bool:
        return self.count == self.capacity


class Node:
    def __init__(self, value):
        self.value = value
        self.next = None


class LinkedQueue(Queue[T]):
    def __init__(self):
        self.first = None
        self.last = None
        self.count = 0

    def enqueue(self, item: T):
        node = Node(item)
        if self.last == None:
            self.first = node
        else:
            self.last.next = node
        self.last = node
        self.count = self.count + 1

    def dequeue(self) -> T:
        if self.first == None:
            raise QueueEmptyException("the queue is empty")
        node = self.first
        self.first = node.next
        if self.first == None:
            self.last = None
        self.count = self.count - 1
        return node.value

    def size(self) -> int:
        return self.count

    def isEmpty(self) -> bool:
        return self.count == 0


class StackQueue(Queue[T]):
    def __init__(self):
        self.inStack = []
        self.outStack = []

    def enqueue(self, item: T):
        self.inStack.append(item)

    def dequeue(self) -> T:
        if self.isEmpty():
            raise QueueEmptyException("the queue is empty")
        if len(self.outStack) == 0:
            while len(self.inStack) > 0:
                self.outStack.append(self.inStack.pop())
        return self.outStack.pop()

    def size(self) -> int:
        return len(self.inStack) + len(self.outStack)

    def isEmpty(self) -> bool:
        return self.size() == 0


def testOneQueue(q, items):
    for item in items:
        q.enqueue(item)
    print("size", q.size(), "full", q.isFull())
    out = []
    while q.isEmpty() == False:
        out.append(q.dequeue())
    print(out)


def testQueues():
    print("Queue tests")
    numbers: Queue[int] = CircularQueue(3)
    testOneQueue(numbers, [1, 2, 3])
    numbers.enqueue(4)
    numbers.enqueue(5)
    print(numbers.dequeue())
    numbers.enqueue(6)
    numbers.enqueue(7)
    try:
        numbers.enqueue(8)
    except QueueFullException as e:
        print("QueueFullException:", e)
    words: Queue[str] = LinkedQueue()
    testOneQueue(words, ["north", "south", "east", "west"])
    try:
        words.dequeue()
    except QueueEmptyException as e:
        print("QueueEmptyException:", e)
    stacks: Queue[str] = StackQueue()
    testOneQueue(stacks, ["a", "b", "c"])
    stacks.enqueue("d")
    stacks.enqueue("e")
    print(stacks.dequeue())
    stacks.enqueue("f")
    testOneQueue(stacks, [])


class Stats:
    electric = 0
    gas = 0
    people = 0
    robots = 0
    dining = 0
    notDining = 0
    diningPeople = 0
    diningRobots = 0
    consumptionElectric = 0
    consumptionGas = 0
    served = 0


class Refuelable(ABC):
    @abstractmethod
    def accepts(self, type):
        pass

    @abstractmethod
    def refuel(self, car):
        pass


class Dineable(ABC):
    @abstractmethod
    def accepts(self, passengers):
        pass

    @abstractmethod
    def serveDinner(self, car):
        pass


class ElectricStation(Refuelable):
    def __init__(self, logger):
        self.logger = logger

    def accepts(self, type):
        return type == CarType.ELECTRIC

    def refuel(self, car):
        Stats.electric += 1
        Stats.consumptionElectric += car.consumption
        self.logger.info(f"Refueling electric car {car.id}")


class GasStation(Refuelable):
    def __init__(self, logger):
        self.logger = logger

    def accepts(self, type):
        return type == CarType.GAS

    def refuel(self, car):
        Stats.gas += 1
        Stats.consumptionGas += car.consumption
        self.logger.info(f"Refueling gas car {car.id}")


class PeopleDinner(Dineable):
    def __init__(self, logger):
        self.logger = logger

    def accepts(self, passengers):
        return passengers == Passengers.PEOPLE

    def serveDinner(self, car):
        Stats.dining += 1
        Stats.diningPeople += 1
        self.logger.info(f"Serving dinner to people in car {car.id}")


class RobotDinner(Dineable):
    def __init__(self, logger):
        self.logger = logger

    def accepts(self, passengers):
        return passengers == Passengers.ROBOTS

    def serveDinner(self, car):
        Stats.dining += 1
        Stats.diningRobots += 1
        self.logger.info(f"Serving dinner to robots in car {car.id}")


class NoDining(Dineable):
    def accepts(self, passengers):
        return False

    def serveDinner(self, car):
        pass


def testServices():
    print("Service tests")
    log = makeTestLogger("Service")
    car1 = Car(1, CarType.ELECTRIC, Passengers.ROBOTS, True, 20)
    car2 = Car(2, CarType.GAS, Passengers.PEOPLE, True, 35)
    fuels = [ElectricStation(log), ElectricStation(log), GasStation(log)]
    for f in fuels:
        for car in [car1, car2]:
            if f.accepts(car.type):
                f.refuel(car)
    dinners = [PeopleDinner(log), RobotDinner(log)]
    for d in dinners:
        for car in [car1, car2]:
            if d.accepts(car.passengers):
                d.serveDinner(car)
    print("electric", Stats.electric, "gas", Stats.gas, "dining", Stats.dining)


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


def testStation():
    print("Station tests")
    log = makeTestLogger("Station")
    north = CarStation("north", CircularQueue(8), ElectricStation(log), PeopleDinner(log), log)
    express = CarStation("express", LinkedQueue(), GasStation(log), NoDining(), log)
    car1 = Car(1, CarType.ELECTRIC, Passengers.PEOPLE, True, 20)
    car2 = Car(2, CarType.ELECTRIC, Passengers.ROBOTS, True, 30)
    car3 = Car(3, CarType.GAS, Passengers.ROBOTS, False, 15)
    car4 = Car(4, CarType.GAS, Passengers.PEOPLE, True, 40)
    for car in [car1, car2, car3, car4]:
        for s in [north, express]:
            print(s.name, "can serve car", car.id, ":", s.canServe(car))
            if s.canServe(car):
                s.addCar(car)
    north.serveCars()
    express.serveCars()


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


def testStationFactory():
    print("StationFactory tests")
    factory = StationFactory(LoggerFactory(Config()))
    lines = ["ELECTRIC PEOPLE circular 8", "GAS NONE linked", "GAS ROBOTS stacks", "DIESEL ROBOTS linked",
             "GAS PEOPLE teleport", "GAS ROBOTS circular", "GAS"]
    number = 0
    for line in lines:
        number=number+1
        try:
            s = factory.create("test" + str(number), line)
            print("built", s.name)
        except ConfigException as e:
            print("ConfigException:", e)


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


def testDispatcher():
    print("Dispatcher tests")
    loggers = LoggerFactory(Config())
    factory = StationFactory(loggers)
    stations = [factory.create("tiny", "GAS NONE circular 1"), factory.create("north", "ELECTRIC PEOPLE linked")]
    dispatcher = Dispatcher(stations, 3, loggers.create("Dispatcher"))
    cars = [Car(1, CarType.GAS, Passengers.PEOPLE, False, 20),
            Car(2, CarType.GAS, Passengers.ROBOTS, False, 30),
            Car(3, CarType.ELECTRIC, Passengers.PEOPLE, True, 15),
            Car(4, CarType.ELECTRIC, Passengers.ROBOTS, True, 40),
            Car(5, CarType.GAS, Passengers.ROBOTS, False, 25)]
    for car in cars:
        try:
            dispatcher.dispatch(car)
        except NoStationException as e:
            print("NoStationException:", e)
    dispatcher.finish()


def printStats(reader, unserved):
    mine = {}
    mine["TOTAL"] = reader.total
    mine["REJECTED"] = reader.rejected
    mine["ELECTRIC"] = Stats.electric
    mine["GAS"] = Stats.gas
    mine["PEOPLE"] = Stats.people
    mine["ROBOTS"] = Stats.robots
    mine["DINING"] = Stats.dining
    mine["NOT_DINING"] = Stats.notDining
    mine["DINING_BY"] = {"PEOPLE": Stats.diningPeople, "ROBOTS": Stats.diningRobots}
    mine["CONSUMPTION"] = {"ELECTRIC": Stats.consumptionElectric, "GAS": Stats.consumptionGas}
    mine["SERVED"] = Stats.served
    mine["UNSERVED"] = unserved
    print(json.dumps(mine, indent=4))
    compareStats(mine)


def compareStats(mine):
    if os.path.exists("stats.json") == False:
        print("There is no stats.json here, nothing to compare with")
        return
    f = open("stats.json")
    expected = json.load(f)
    f.close()
    different = 0
    for key in expected:
        if key == "SEED":
            continue
        if mine[key] != expected[key]:
            different = different + 1
            print(f"{key} is different: mine {mine[key]}, stats.json {expected[key]}")
    if different == 0:
        print("My stats match stats.json")
    else:
        print(f"{different} numbers do not match stats.json")


def run(configPath):
    try:
        config = Config.load(configPath)
        loggers = LoggerFactory(config)
        inputPath = config["input"]
        if inputPath == None:
            raise ConfigException("the input key is missing, I do not know which cars file to read")
        every = config.getOr("serve.every", "5")
        if every.isdigit() == False or int(every) == 0:
            raise ConfigException(f"serve.every = {every} must be a number bigger than 0")
        serveEvery = int(every)
    except FileNotFoundError:
        print(f"ERROR: the config file {configPath} does not exist")
        sys.exit(1)
    except ConfigException as e:
        print(f"ERROR: bad config, {e}")
        sys.exit(1)

    mainLog = loggers.create("Main")
    stationFactory = StationFactory(loggers)
    stations = []
    for key in config.keys():
        if key.startswith("station."):
            name = key.replace("station.", "", 1)
            try:
                stations.append(stationFactory.create(name, config[key]))
            except ConfigException as e:
                mainLog.error(f"Broken station line, I skip this station: {e}")
    if len(stations) == 0:
        mainLog.error("There is no good station in the config, nothing to do")
        sys.exit(1)

    if inputPath.endswith(".json"):
        reader = JsonCarReader(inputPath, loggers.create("Reader"))
    else:
        reader = LinesCarReader(inputPath, loggers.create("Reader"))
    try:
        cars = reader.readAll()
    except FileNotFoundError:
        mainLog.error(f"The cars file {inputPath} does not exist")
        sys.exit(1)

    dispatcher = Dispatcher(stations, serveEvery, loggers.create("Dispatcher"))
    unserved = 0
    for car in cars:
        try:
            dispatcher.dispatch(car)
        except NoStationException as e:
            unserved = unserved + 1
            mainLog.error(f"{e}")
    dispatcher.finish()
    mainLog.info(f"Final stats: {Stats.served} served, {reader.rejected} rejected, {unserved} unserved")
    printStats(reader, unserved)


if len(sys.argv) > 1:
    run(sys.argv[1])
else:
    testQueues()
    testStation()
    testStationFactory()
    testDispatcher()
