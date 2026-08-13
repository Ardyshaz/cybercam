from vision import Debouncer, ObjectTracker, count_fingers, derived_gesture


def points():
    return [(0.0, 0.0, 0.0) for _ in range(21)]


def test_pinch_geometry():
    p=points();p[5]=(0,0,0);p[17]=(100,0,0);p[4]=(50,50,0);p[8]=(55,50,0)
    assert derived_gesture(p)=="PINCH"


def test_point_geometry():
    p=points();p[5]=(0,0,0);p[17]=(100,0,0);p[6]=(20,0,0);p[8]=(80,0,0)
    for tip,pip in ((12,10),(16,14),(20,18)):p[tip]=(5,0,0);p[pip]=(10,0,0)
    p[4]=(100,100,0)
    assert derived_gesture(p)=="POINTING"


def test_debounce_enter_active_exit():
    d=Debouncer(3,2)
    assert d.update("OPEN_PALM")[0] is None
    assert d.update("OPEN_PALM")[0] is None
    assert d.update("OPEN_PALM")==("ENTER","OPEN_PALM")
    assert d.update("OPEN_PALM")==("ACTIVE","OPEN_PALM")
    assert d.update(None)[0] is None
    assert d.update(None)==("EXIT","OPEN_PALM")


def test_object_allowlist_contains_priority_objects():
    assert {"cell phone","laptop","keyboard","mouse","cup","bottle","book","tv","remote"} <= ObjectTracker.ALLOWED

def test_improved_object_defaults_balance_recall_and_stability():
    import inspect
    signature=inspect.signature(ObjectTracker.__init__)
    assert signature.parameters["width"].default==416
    assert signature.parameters["candidate_confidence"].default==.25
    assert signature.parameters["confirmation_frames"].default==2


def test_finger_count():
    p=points();p[5]=(0,0,0);p[17]=(100,0,0)
    for tip,pip in ((8,6),(12,10),(16,14)):
        p[tip]=(80,0,0);p[pip]=(20,0,0)
    p[20]=(5,0,0);p[18]=(10,0,0);p[4]=(10,0,0)
    assert count_fingers(p)==3
