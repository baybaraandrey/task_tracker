"""Offline release gates and transaction tests for the field guide."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from flask_migrate import upgrade, downgrade

from exercise_tracker import db
from exercise_tracker.levels import discovery, collection, schema
from exercise_tracker.levels.scoring import THRESHOLDS, level
from exercise_tracker.models import Exercise
from tools.fieldguide import images
from tools.fieldguide.validate import validate
from test_learning_checks import stewart
from test_levels import chart, file_app, library, post


def test_catalog_and_all_images():
    rows = collection.catalog()
    validate(rows)
    report = images.audit(rows)
    assert not report['missing'] and not report['duplicates'], report
    review = json.loads((images.ROOT / 'tools/fieldguide/review.json').read_text())
    assert report['near'] == review['near']
    assert set(images.ART.glob('*.webp')) == {images.ART / r[k] for r in rows for k in images.SIZES}
    for r in rows:
        for key in images.SIZES:
            assert images.digest((images.ART / r[key]).read_bytes()) == review['files'][r[key]]


def test_reject_invalid_catalog(monkeypatch, tmp_path):
    rows = collection.catalog()
    for change in [dict(level=0),dict(level=1001),dict(level=2),dict(name=' SEA-star '),
                   dict(thumb='../a.webp'),dict(taxon=rows[1]['taxon']),dict(license='unknown'),
                   dict(creator=''),dict(status='SYNONYM'),dict(scientific=rows[1]['scientific'])]:
        with pytest.raises(ValueError):
            validate([dict(rows[0], **change), *rows[1:]])
    with pytest.raises(ValueError):
        validate(rows[:-1])
    for n in (0,1001):
        with pytest.raises(ValueError):
            collection.creature(n)
    sample = rows[:2]
    (tmp_path / sample[0]['thumb']).write_bytes(b'bad')
    for row in sample:
        (tmp_path / row['portrait']).write_bytes((images.ART / sample[0]['portrait']).read_bytes())
    monkeypatch.setattr(images, 'ART', tmp_path)
    result = images.audit(sample)
    assert len(result['missing']) == 2 and result['duplicates'] == [(2,1,'portrait')]


def test_opening_exploration_and_backfill(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        upgrade(revision='c8ae41dc920b')
        stewart()
        db.session.remove()
        upgrade()
        discovery.install(db.session.connection())
        assert discovery.highest() == 8
        assert all(row.discovered_at is None for row in db.session.execute(discovery.history.select()))
        client = app.test_client()
        page = client.get('/statistics')
        assert 'Hermit crab' in page.text and 'Mantis shrimp' in page.text
        assert 'New discovery' not in page.text and 'Glasswing drifter' not in page.text
        assert '1000.webp' not in page.text and '8 / 1,000' in page.text
        assert len(client.get('/statistics/creatures').json) == 1000
        for n in (0,1001):
            assert client.get(f'/statistics/creatures/{n}').status_code == 404
        assert client.get('/statistics/creatures/901').json['origin']=='Fiction'
        assert client.get('/statistics/creatures/1000').json['name']=='Alien'
        assert discovery.highest() == 8
        db.session.remove()
        downgrade(revision='c8ae41dc920b')
        assert db.session.scalar(db.select(db.func.sum(schema.credits.c.xp))) == 290


def test_correction_rebound_and_refresh(client):
    assert discovery.highest() == 1
    assert 'Jellyfish' in client.get('/statistics').text
    stewart()
    assert chart(client)['timeline']['scenario'][-1] >= 9
    assert discovery.highest() == 8
    for key,expected in [(30,8),(31,9)]:
        post(client,key)
        page = client.get(f'/exercises/{key}').text
        assert ('New discovery' in page) == (expected == 9)
        assert discovery.highest() == expected
    assert 'Mantis shrimp' in page and '5 / 46 XP' in page
    assert 'New discovery' not in client.get('/exercises/31').text
    post(client,31,False)
    assert chart(client)['current'] == 8 and discovery.highest() == 9
    post(client,31)
    assert 'New discovery' not in client.get('/exercises/31').text
    assert db.session.scalar(db.select(db.func.count()).select_from(discovery.history)) == 9
    discovery.verify(db.session.connection())


def test_jump_revalue_and_undo(client):
    stewart()
    client.post('/statistics/weights/1', data={'xp':'30','reason':'Multi-step problems'})
    url = '/statistics/revalue'
    def apply(**kwargs):
        token = re.search('name="token" value="([^"]+)"', client.get(url).text)[1]
        return client.post(url, data=dict(token=token, **kwargs), follow_redirects=True).text
    top = level(870)
    page = apply(confirm='yes')
    assert f'{top-8} new discoveries' in page and f'Levels 9–{top}' in page
    assert discovery.highest() == top
    assert 'new discoveries' not in apply(undo='1')
    assert discovery.highest() == top and chart(client)['current'] == 8
    assert 'new discoveries' not in apply(confirm='yes')
    discovery.verify(db.session.connection())


def test_concurrent_threshold(tmp_path):
    app = file_app(tmp_path)
    with app.app_context():
        db.create_all()
        library(3)
        for key in (1,2):
            post(app.test_client(),key)
    barrier = Barrier(2)
    def attempt(_):
        client = app.test_client()
        barrier.wait(timeout=5)
        post(client,3)
        return 'New discovery' in client.get('/exercises/3').text
    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(attempt,range(2))) == 1
    with app.app_context():
        assert discovery.highest() == 2
        discovery.verify(db.session.connection())


def test_final_boundaries_and_delete(client):
    library(1)
    added = 0
    for target in (900,901,999,1000):
        needed = (THRESHOLDS[target-1]+9)//10
        db.session.execute(Exercise.__table__.insert(), [
            dict(chapter_id=1, identifier=f'practice-{i}', solved=True)
            for i in range(added,needed)])
        added = needed
        db.session.commit()
        discovery.verify(db.session.connection())
        assert discovery.highest() == target
    assert added == 9990
    for xp in (99900,99910):
        page = client.get('/statistics').text
        assert 'Collection complete' in page and '1001.webp' not in page and 'Alien' in page
        assert chart(client)['xp'] == xp
        if xp == 99900:
            post(client,1)
    db.session.delete(db.session.get(Exercise,1))
    db.session.commit()
    discovery.verify(db.session.connection())
    assert discovery.highest() == 1000
