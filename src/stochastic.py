import math
import random

import numpy as np


class RandomVar(object):
    def __init__(self):
        self.Sampling = []
        self.Parameters = dict()
        self.active = False

    def getParameters(self):
        return self.Parameters

    def getSampling(self):
        return self.Sampling

    def generateDataPoints(self):
        pass

    def sampleValue(self):
        if len(self.Sampling) == 1:
            if self.active:
                self.generateDataPoints()
        return random.choice(self.getSampling())


class NormalVar(RandomVar):
    """Generate and reuse normally distributed processing times."""

    def generateDataPoints(self):
        """Generate 25 values between 0.8 and 2.5 times the original time."""
        # Keep the original duration as the distribution's mean.
        mean = self.Sampling[0]
        if not math.isfinite(mean) or mean <= 0:
            raise ValueError("The mean processing time must be finite and positive")

        variance = 5.0
        std_dev = math.sqrt(variance)
        self.Parameters.update(mean=mean, variance=variance)
        # No fixed seed: each run generates a new sample.
        rng = np.random.default_rng()

        values = []
        # Keep drawing until 25 values within the limits have been collected.
        while len(values) < 25:
            value = rng.normal(loc=mean, scale=std_dev)
            # Redraw values outside the limits, including the limits themselves.
            if 0.8 * mean < value < 2.5 * mean:
                values.append(value)
        # Preserve the original duration at index 0 for planning.
        self.Sampling[1:] = values
