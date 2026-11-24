import sys
import random
from abc import ABC, abstractmethod
from datetime import datetime
from enum import Enum


class LogLevel(Enum):
    TRACE = 1
    INFO = 2
    WARN = 3
    ERROR = 4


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


class Formatter:
    random_messages = {
        LogLevel.TRACE: ["Checking the next step", "Still working", "Looking closer"],
        LogLevel.INFO: ["Operation completed", "Everything looks good", "Here is your result"],
        LogLevel.WARN: ["Be careful", "This looks strange", "Something is not right"],
        LogLevel.ERROR: ["Something went wrong", "This did not work", "Please check the input"],
    }

    def __init__(self, format="[%t] [%l] %n: %m"):
        self.__format = format

    def format(self, level, name, message):
        line = self.__format
        line = line.replace("%t", datetime.now().strftime("%H:%M:%S"))
        line = line.replace("%l", level.name)
        line = line.replace("%n", name)
        line = line.replace("%r", random.choice(Formatter.random_messages[level]))
        line = line.replace("%m", message)
        return line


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
    app = Logger("App", Formatter(), ConsoleSink())
    app.info("This is an info message")
    app.trace("This trace is hidden")
    Logger.set_level(LogLevel.TRACE)
    app.trace("Now the trace is printed")
    Logger.set_level(LogLevel.INFO)


def testSinks():
    print("Sink tests")
    formatter = Formatter("[%t] [%l] %n: %m")
    both = MultiSink([ConsoleSink(), FileSink("app.log")])
    logger = Logger("Main", formatter, both)
    logger.info("Hello")
    logger.warn("This line is on the screen and in app.log")
    onlyFile = Logger("Quiet", formatter, FileSink("app.log"))
    onlyFile.info("This line is only in app.log")
    multi = MultiSink([both, FileSink("second.log")])
    Logger("Multi", formatter, multi).info("A MultiSink inside a MultiSink")


test_logger()
testSinks()
