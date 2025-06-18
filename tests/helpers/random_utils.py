class DeterministicRandom:
    def __init__(self, uniform_value=0.0, randint_value=None):
        self.uniform_value = uniform_value
        self.randint_value = randint_value

    def uniform(self, *args, **kwargs):
        return self.uniform_value

    def randint(self, low, high=None):
        if self.randint_value is not None:
            return self.randint_value
        return low
