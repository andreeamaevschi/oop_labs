import sys
import json
import random
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum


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
    level = LogLevel.INFO

    def __init__(self, name, formatter, sink):
        self.__name = name
        self.__formatter = formatter
        self.__sink = sink

    @classmethod
    def set_level(cls, new_level):
        cls.level = new_level

    def log(self, msg_level, message):
        if msg_level.value < Logger.level.value:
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
    Logger.set_level(LogLevel.TRACE)
    app.trace("Now the trace is printed")
    Logger.set_level(LogLevel.INFO)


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


test_logger()
testSinks()
testFormatters()
testConfig()
