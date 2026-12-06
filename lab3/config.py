from logger import LogLevel, Logger, ConsoleSink, FileSink, MultiSink, PatternFormatter, JsonFormatter


class ConfigException(Exception):
    pass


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
