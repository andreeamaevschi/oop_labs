import sys
import os
import json
from config import ConfigException, Config, LoggerFactory
from cars import LinesCarReader, JsonCarReader
from services import Stats
from stations import StationFactory, Dispatcher, NoStationException
from tests import testQueues, testStation, testStationFactory, testDispatcher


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
