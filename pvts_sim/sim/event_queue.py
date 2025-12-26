"""Event queue for discrete-event simulation."""
import heapq
from typing import List, Optional

from pvts_sim.types import Event


class EventQueue:
    """Heap-based priority queue for discrete events."""
    
    def __init__(self):
        self._heap: List[Event] = []
        self._seq_counter = 0
    
    def push(self, time_ns: int, kind: str, payload: dict) -> None:
        """Add an event to the queue."""
        event = Event(time_ns=time_ns, kind=kind, payload=payload, seq=self._seq_counter)
        self._seq_counter += 1
        heapq.heappush(self._heap, event)
    
    def pop(self) -> Optional[Event]:
        """Remove and return the next event, or None if empty."""
        if self._heap:
            return heapq.heappop(self._heap)
        return None
    
    def peek(self) -> Optional[Event]:
        """Return the next event without removing it."""
        if self._heap:
            return self._heap[0]
        return None
    
    def empty(self) -> bool:
        """Check if queue is empty."""
        return len(self._heap) == 0
    
    def size(self) -> int:
        """Return number of events in queue."""
        return len(self._heap)

