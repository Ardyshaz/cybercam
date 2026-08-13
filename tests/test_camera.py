from camera import is_virtual_camera


def test_virtual_camera_names_are_recognized():
    assert is_virtual_camera("OBS Virtual Camera")
    assert is_virtual_camera("NDI Webcam Video 1")
    assert is_virtual_camera("vMix Video External 2")
    assert not is_virtual_camera("HP 5MP Camera")
