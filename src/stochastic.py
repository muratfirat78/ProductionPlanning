from math import ceil, floor, isfinite, log
import random


#______________________________________________________________________________________________________
class RandomVar(object):
    def __init__(self):
        self.Sampling = []
        self.Parameters = dict()
        self.SampledValue = None
        self.HasSampledValue = False
        self.DebugLog = None  # TEMP DEBUG: remove before committing.

    def getParameters(self):
        return self.Parameters
        

    def getSampling(self):
        return self.Sampling

    def sampleValue(self):
        """Return the first draw, reusing it for this variable's lifetime."""
        if not self.HasSampledValue:
            self.SampledValue = self._drawSample()
            self.HasSampledValue = True
        return self.SampledValue

    def _drawSample(self):
        """Choose a candidate uniformly from the sampling list."""
        return random.choice(self.getSampling())

class LogNormalVar(RandomVar):
    def __init__(self):
        super().__init__()

    def _drawSample(self):
        """Draw a whole duration within 80-150%, when the range allows it."""
        duration = self.Sampling[0]

        mean = log(duration)
        sigma = 0.2
        self.Parameters.update(mean=mean, sigma=sigma)
        while True:
            value = random.lognormvariate(mean, sigma)
            # bounded to 80-150%
            if 0.8 * duration <= value <= 1.5 * duration:
                lower = max(1, ceil(0.8 * duration))
                upper = floor(1.5 * duration)
                rounded = max(1, round(value))
                return max(lower, min(rounded, upper)) if lower <= upper else rounded
        

class NormalVar(RandomVar):
    def __init__(self):
        super().__init__()

    def _drawSample(self):
        """Choose a candidate using a normally distributed index."""
        N = len(self.Sampling)
        mean_index = (N - 1) / 2
        std_index = N / 6
        self.Parameters.update(mean_index=mean_index, std_index=std_index)
        index = int(random.normalvariate(mean_index, std_index))

        index = max(0, min(index, len(self.Sampling) - 1))
        return self.Sampling[index]
#____________________________________________________________________________________

    
