"""Cancelled preparation must stop before starting network or leaving a .part."""
import threading
from voice_lab.registry.models import download
from voice_lab.paths import ROOT
cancel=threading.Event();cancel.set()
try:download('http://127.0.0.1:1/must-not-connect',ROOT/'models/cancel-fixture.bin',cancel_event=cancel)
except InterruptedError:print('Download cancellation PASS')
else:raise AssertionError('Cancelled request proceeded')
assert not (ROOT/'models/cancel-fixture.bin.part').exists()
