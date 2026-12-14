## Summary
Briefly describe the changes in this pull request.

## Checklist
- [ ] Preserves 100% local execution (no cloud/network calls)
- [ ] Preserves fail-closed `privacy_mode` behavior (no unmasked frame leaks)
- [ ] Ran `python -m compileall -q app.py camera.py config.py mask.py tracker.py virtual_camera.py`
- [ ] Ran `pytest -q` and all tests pass
- [ ] Updated `README.md` or `docs/` if controls/config changed
