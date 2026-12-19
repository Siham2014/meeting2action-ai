"""Helpers des tests de réunion en direct."""

from __future__ import annotations

import io
import wave

from app import stt

from helpers import create_meeting

PARTICIPANTS = ["Sara", "Youssef", "Fatima"]


def make_meeting(client, participants=None, title="Réunion live"):
    response = create_meeting(client, title=title, transcript="", participants=participants or PARTICIPANTS)
    assert response.status_code == 200, response.text
    return response.json()["id"]


def live_url(meeting_id: str, suffix: str = "") -> str:
    return f"/api/meetings/{meeting_id}/live{suffix}"


def start_live(client, meeting_id: str, **kwargs):
    body = {"mic_consent": True, **kwargs}
    response = client.post(live_url(meeting_id, "/start"), json=body)
    assert response.status_code == 200, response.text
    return response.json()


def say(client, meeting_id: str, text: str, speaker: str | None = None, client_id: str = ""):
    response = client.post(
        live_url(meeting_id, "/segments"),
        json={"text": text, "speaker": speaker, "client_id": client_id},
    )
    assert response.status_code == 200, response.text
    return response.json()


def analyze(client, meeting_id: str, force: bool = True):
    response = client.post(live_url(meeting_id, "/analyze"), json={"force": force})
    assert response.status_code == 200, response.text
    return response.json()


def state(client, meeting_id: str):
    response = client.get(live_url(meeting_id))
    assert response.status_code == 200, response.text
    return response.json()


def wav_bytes(seconds: float = 0.5, rate: int = 16000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(b"\x00\x00" * int(seconds * rate))
    return buffer.getvalue()


class FakeStt:
    """Moteur STT factice : renvoie des textes préprogrammés."""

    name = "fake"

    def __init__(self, texts=None, available=True):
        self.texts = list(texts or [])
        self.calls = 0
        self.hints = []
        self.available = available

    def status(self):
        return self.available, "fake stt"

    def transcribe(self, pcm_wav, language, hint=""):
        self.calls += 1
        self.hints.append(hint)
        if not self.available:
            raise stt.SttUnavailable("fake stt unavailable")
        if not self.texts:
            return []
        return [stt.SttResult(self.texts.pop(0), 0.0, 1.0, 0.9)]
