from ai.audio.devices import choose_input_device, default_input_device


def test_choose_input_device_uses_windows_default(monkeypatch) -> None:
    monkeypatch.setattr("ai.audio.devices.default_input_device", lambda: 1)
    monkeypatch.setattr("ai.audio.devices.describe_input_device", lambda device: f"mic-{device}")
    assert choose_input_device(None) == 1
    assert choose_input_device(7) == 7


def test_default_input_device_reads_sounddevice(monkeypatch) -> None:
    class FakeDefault:
        device = [1, 5]

    monkeypatch.setattr("ai.audio.devices.sd.default", FakeDefault)
    assert default_input_device() == 1
