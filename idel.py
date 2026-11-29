from rapidfuzz import fuzz
from voice import Voice
from PySide6.QtCore import QObject, SignalInstance, Signal


class IdleMode(QObject):
    acivation_phrase: str = "بوتي"
    activated = Signal()
    minimum: int = 70

    def __init__(self):
        super().__init__()
        self.live = Voice.Live()
        self.live.talk.connect(self.activate)

    def start(self):
        self.live.start()

    def activate(self, text):
        s=fuzz.ratio(self.acivation_phrase, text)
        print(f"Score: {s}")
        if s>self.minimum:
            print("_______________ Activate _________________________")
            self.live.stop()
            self.activated.emit()
