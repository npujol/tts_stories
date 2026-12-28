from unittest.mock import call, patch

import pytest

from app.serializers import Language, RawStory
from app.tts_processors.google import GoogleTTS


@pytest.fixture
def processor():
    return GoogleTTS(RawStory(url="https://example.com", language=Language.ENGLISH))


@pytest.mark.parametrize("delays", [[], [3, 6], [3, 6, 12, 24]])
def test_backoff_stops_after_success(processor, tmp_path, delays):
    path = tmp_path / "speech.mp3"
    with (
        patch("app.tts_processors.google.gTTS") as tts,
        patch("app.tts_processors.google.time.sleep") as sleep,
    ):
        save = tts.return_value.save
        save.side_effect = [OSError("temporary")] * len(delays) + [None]
        processor._make_tts("Hello", path)

    assert save.call_args_list == [call(str(path))] * (len(delays) + 1)
    assert sleep.call_args_list == [call(2)] + [call(delay) for delay in delays]


def test_last_failure_is_propagated_without_another_delay(processor, tmp_path):
    with (
        patch("app.tts_processors.google.gTTS") as tts,
        patch("app.tts_processors.google.time.sleep") as sleep,
    ):
        tts.return_value.save.side_effect = OSError("unavailable")
        with pytest.raises(OSError, match="unavailable"):
            processor._make_tts("Hello", tmp_path / "speech.mp3")

    assert tts.return_value.save.call_count == 5
    assert sleep.call_args_list == [call(2), call(3), call(6), call(12), call(24)]
