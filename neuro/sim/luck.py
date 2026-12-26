"""Every random draw of the world. A STREAM OF ITS OWN for each thing that draws - a mob and a purpose, the rounds, the touches: how often one stream is asked
changes no other, so what one mob does, or a rule switched on, does not shift the luck of the rest. The same seed gives the same draws in every process.

    luck = Luck(seed)
    luck.of("mob", 12, "walk").random()         a random.Random; asked again for the same names it begins anew: the owner keeps it"""
import random


class Luck:
    def __init__(self, seed: int):
        self.seed = seed

    def of(self, *names) -> random.Random:
        return random.Random("/".join(map(str, (self.seed, *names))))       # (a text seeds by its SHA-512, never by Python's own hash)
