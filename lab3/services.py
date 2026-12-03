from abc import ABC, abstractmethod
from cars import CarType, Passengers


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
