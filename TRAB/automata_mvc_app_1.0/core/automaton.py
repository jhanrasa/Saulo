
from typing import List

class DFA:
    def __init__(self, alphabet, states, start, accepting, transitions):
        self.alphabet = set(alphabet)
        self.states = set(states)
        self.start = start
        self.accepting = set(accepting)
        self.delta = transitions

    def run(self, word: str):
        state = self.start
        trace: List[str] = [state]
        for ch in word:
            if ch not in self.alphabet:
                return False, trace
            state = self.delta[state][ch]
            trace.append(state)
        return (state in self.accepting), trace
