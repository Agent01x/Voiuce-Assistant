# import json

# import time as timelib
# import sounddevice as sd
# import json
# from vosk import Model, KaldiRecognizer
# from agentimport send
# import numpy as np
# from voice import Voice
# MODEL_PATH = "./vosk-model-ar-mgb2-0.4"
# SAMPLE_RATE = 16000
# BLOCKSIZE = 1024*12  # ~64ms لكل بلوك عند 16kHz
# SILENCE_THRESHOLD = 500  # عدّلها حسب مستوى الميكروفون والضوضاء المحيطة
# SILENCE_DURATION = 1.0  # ثانية واحدة من الصمت بعد الكلام قبل الإرسال
# audio_chunks = []
# speaking = False
# last_voice_time = None

# print("Loading Arabic speech model...")
# model = Model(MODEL_PATH)
# recognizer = KaldiRecognizer(model, SAMPLE_RATE)

# print("Listening... Speak now (Ctrl+C to stop)\n")


# # def is_speech(pcm_int16: np.ndarray) -> bool:
# #     rms = np.sqrt(np.mean(pcm_int16.astype(np.float32) ** 2))
# #     return rms > SILENCE_THRESHOLD


# # def callback(indata, frames, time, status):
# #     global speaking, last_voice_time

# #     now = timelib.monotonic()
# #     samples = np.frombuffer(indata, dtype=np.int16)

# #     if is_speech(samples):
# #         speaking = True
# #         last_voice_time = now
# #         audio_chunks.append(bytes(indata))
# #     elif speaking:
# #         audio_chunks.append(bytes(indata))
# #         if last_voice_time is not None and (now - last_voice_time) >= SILENCE_DURATION:
# #             # اكتمل الكلام: خذ البيانات وأفرغ البافر ثم أرسل في خيط/مهمة منفصلة
# #             utterance = b"".join(audio_chunks)
# #             audio_chunks.clear()
# #             speaking = False
# #             last_voice_time = None
# #     if status:
# #         print(status)

# #     if recognizer.AcceptWaveform(bytes(indata)):
# #         result = json.loads(recognizer.Result())
# #         text = result.get("text", "")

# #         if text:
# #             print(text, flush=True)
# #             exe(text)

# #     # else:
# #     #     partial = json.loads(recognizer.PartialResult())
# #     #     text = partial.get("partial", "")

# #     #     if text:
# #     #         print("\r" + text + " " * 20, end="", flush=True)


# def exe(text: str) -> None:
#     send(text)


# try:
#     with sd.RawInputStream(
#         samplerate=SAMPLE_RATE,
#         blocksize=BLOCKSIZE,
#         dtype="int16",
#         channels=1,
#         callback=callback,
#     ):
#         while True:
#             sd.sleep(1000)

# except KeyboardInterrupt:
#     print("\nStopped.")

from win import *
from enum import Enum
from pathlib import Path
from idel import IdleMode
import os


class AppMode(Enum):
    SOUND = 1
    CHAT = 2
    IDLE = 3


class Config:
    api_url: str
    llm: str
    stt: str
    tts: str
    local_sound: bool
    default_mode: AppMode = AppMode.CHAT

    def __init__(self, **data):
        self.__dict__.update(data)


class App:
    Mode: AppMode = AppMode.CHAT

    def __init__(self):

        try:
            self.localData = Path(os.environ["HOME"]) / ".local" / "share" / "hamedi"
            with open(self.localData / "config.json", "r") as config_file:
                self.config = Config(**json.load(config_file))

        except Exception as e:
            print(f"Failed to load config file: {e}")
            sys.exit()

        Agent.LLM_MODEL = self.config.llm
        Agent.STT_MODEL = self.config.stt
        Agent.TTS_MODEL = self.config.tts
        self.idle = IdleMode()
        self.idle.activated.connect(self.startChatMode)

        self.recorder = Voice.Recorder()
        self.Mode = AppMode(self.config.default_mode)
        print(f"App Mode: {self.Mode}")
        Agent.api_url = self.config.api_url
        self.app = QApplication(sys.argv)
        self.window = None
        self.live = Voice.Live()
        self.speeker = None
        self.live.talk.connect(self.talk)
        self.Tray = QSystemTrayIcon()
        self.menu = QMenu()

        self.show_act = QAction("Show")
        self.hide_act = QAction("Hide")
        self.quit_act = QAction("Quit")

        self.show_act.triggered.connect(self.startChatMode)
        self.hide_act.triggered.connect(self.startIdleMode)
        self.quit_act.triggered.connect(sys.exit)

        self.menu.addAction(self.show_act)
        self.menu.addAction(self.hide_act)
        self.menu.addAction(self.quit_act)

        self.Tray.setContextMenu(self.menu)
        self.Tray.show()
        self.window=None
        match self.Mode:
            case AppMode.CHAT:
                self.startChatMode()
            case AppMode.SOUND:
                self.startSoundMode()
            case AppMode.IDLE:
                self.startIdleMode()
            case _:

                sys.exit(1)

        sys.exit(self.app.exec())

    #  ----------- Modes --------------------
    def startSoundMode(self):
        if self.window:
            self.window.hide()
            self.window = None
        if self.Mode==AppMode.SOUND:
            return
        self.Mode = AppMode.SOUND
        print(
            "...........................Starting Sound Mode............................"
        )
        self.live.start()

    def startChatMode(self):
        print("--------------------------Starting GUI Mode --------------------------")
        if not self.window or not self.window.isVisible():
            self.window = MainWindow()

            self.recorder.finished.connect(lambda r: self.window.input.setText(r))

            self.window.record_btn_clicked.connect(self.toggle_recording)
            self.window.send_btn_clicked.connect(self.send_message)
            self.window.changeMode.connect(self.startIdleMode)
            self.window.regenerate.connect(self.regenerate_message)
            self.window.show()

    def startIdleMode(self):
        if self.window:
            self.window.hide()
            self.window = None
        if self.Mode==AppMode.IDLE:
            return
        self.Mode = AppMode.IDLE
        self.idle.start()

    # ------------------- Voice -----------------------

    def talk(self, text):
        print(f"User sayed: {text}")
        if self.is_talks_bot(text):
            Agent.send(text)
            self.say(Agent.res)
        pass

    def is_talks_bot(self, text) -> bool:
        return True

    def say(self, text):
        if self.Mode == AppMode.SOUND:
            self.speeker = WorkerService(Agent.speek, text=text)
            self.speeker.start()

    # --------------- Recorder --------------------------

    def toggle_recording(self):
        if not self.recorder.recording:
            self.recorder.start()
            self.window.button.setIcon(self.window.stop_icon)
            self.window.button.setToolTip("إيقاف التسجيل")
        else:
            self.recorder.stop()
            self.window.button.setIcon(self.window.record_icon)
            self.window.button.setToolTip("ابدأ التسجيل")

    # ------------------------ AGENT --------------------------------------

    def send_message(self):
        if self.recorder.recording:
            self.toggle_recording()

        text = self.window.input.text().strip()

        if not text:
            return
        self.window.hide_message()
        # timelib.sleep(1)
        print("sending...")
        self.window.input.clear()
        self.last_user_message = text
        worker = WorkerService(Agent.send, text=text)
        worker.finished.connect(self.window.show_model_message)
        self.show_show_message_worker = worker
        self.show_show_message_worker.start()

    def regenerate_message(self):
        text = getattr(self, "last_user_message", None)
        if not text:
            return
        self.window.hide_message()
        worker = WorkerService(Agent.send, text=text)
        worker.finished.connect(self.window.show_model_message)
        self.show_show_message_worker = worker
        self.show_show_message_worker.start()
