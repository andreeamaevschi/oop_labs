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
