class StabilityFilter:
    def __init__(self, threshold=5):
        self.threshold = threshold
        self.last_state = None
        self.stable_state = None
        self.count = 0

    def update(self, current_state):
        """
        current_state is the matrix or FEN string.
        returns (stable_state, changed)
        """
        if current_state == self.last_state:
            self.count += 1
        else:
            self.count = 0
            self.last_state = current_state

        if self.count >= self.threshold:
            if current_state != self.stable_state:
                self.stable_state = current_state
                return self.stable_state, True
        
        return self.stable_state, False
