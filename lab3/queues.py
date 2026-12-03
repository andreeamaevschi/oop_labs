from abc import ABC, abstractmethod
from typing import Generic, TypeVar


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
