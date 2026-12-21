"""Press Enter for one offline Windows dictation phrase. Output stays in the console."""
import sys

try:
    import clr  # pythonnet  # noqa: F401
except ImportError:  # pragma: no cover - reported at runtime on Windows
    clr = None


def _require_pythonnet() -> None:
    if clr is None:
        raise SystemExit(
            "pythonnet is required on Windows: pip install pythonnet "
            "(see requirements.txt). This module is a no-op on non-Windows hosts."
        )


def recognize_once(timeout_seconds: float = 30.0) -> str:
    """Block until the user speaks, then return the transcript (offline)."""
    _require_pythonnet()
    clr.AddReference("System.Speech")
    from System.Speech.Recognition import SpeechRecognitionEngine, DictationGrammar
    from System import TimeSpan
    engine = SpeechRecognitionEngine()
    try:
        engine.LoadGrammar(DictationGrammar())
        engine.SetInputToDefaultAudioDevice()
        result = engine.Recognize(TimeSpan.FromSeconds(timeout_seconds))
        return str(result.Text) if result is not None else ""
    finally:
        engine.Dispose()


def main():
    while True:
        try:
            input("Press Enter to dictate, Ctrl-C to quit. ")
            print(recognize_once())
            if "--once" in sys.argv:
                return
        except (EOFError, KeyboardInterrupt):
            return


if __name__ == "__main__":
    main()
