from logger import LogLevel, Logger, ConsoleSink, FileSink, MultiSink, PatternFormatter, JsonFormatter
from config import ConfigException, Config, LoggerFactory
from cars import Car, CarType, Passengers, LinesCarReader, JsonCarReader
from queues import Queue, CircularQueue, LinkedQueue, StackQueue, QueueFullException, QueueEmptyException
from services import Stats, ElectricStation, GasStation, PeopleDinner, RobotDinner, NoDining
from stations import CarStation, StationFactory, Dispatcher, NoStationException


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


def testConfig():
    print("Config tests")
    config = Config.load("stations-good.conf")
    print(config.get("log.level"))
    print(config["log.pattern"])
    print(config["log.nothing"])
    print(config.getOr("log.nothing", "my default"))
    print(config.keys())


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
