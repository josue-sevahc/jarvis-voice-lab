"""Tests never write scores or observations into production human evidence."""
import uuid,os
import pytest
from voice_lab.paths import ROOT
os.environ['JVL_JOB_AREA']='.private/pytest-jobs'
@pytest.fixture(autouse=True)
def isolated_assessments(monkeypatch):
    from voice_lab import evaluations
    path=ROOT/'.private/test-assessments'/f'{uuid.uuid4().hex}.json'
    monkeypatch.setattr(evaluations,'STORAGE',path)
    yield
