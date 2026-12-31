"""The travel model of tools/viagem.py with a goal in sight: the search leans towards the end of the way, so that long lists of short legs are worked out sooner. The way found is as cheap as the one of viagem.Country (tests/test_vias.py)."""
import heapq, math
import viagem
from trilha import miles


class Country(viagem.Country):
    def route(self, a, b, party):
        goal, rest = tuple(b), min(1.0, *party["slow"].values()); left = {}; push, pop = heapq.heappush, heapq.heappop
        def to_go(n):
            v = left.get(n)
            if v is None: v = left[n] = miles([self.at(n), goal]) * rest * 0.995
            return v
        class Heap:          # viagem's own search, with the miles still to go added to the order of the queue
            heappush = staticmethod(lambda h, x: push(h, (x[0] + to_go(x[1]), x[0], x[1])))
            @staticmethod
            def heappop(h): return pop(h)[1:] if len(h[0]) == 3 else pop(h)
        kept, viagem.heapq = viagem.heapq, Heap
        try: return super().route(a, b, party)
        finally: viagem.heapq = kept
