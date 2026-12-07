import hashlib,json,pathlib

def test_report_provenance():
    d=json.loads(pathlib.Path('outputs/report.json').read_text())
    assert len(bytes.fromhex(d['source']['sha256']))==hashlib.sha256().digest_size
    assert d['source']['bytes']>100
    assert d['source']['url'].startswith('https://')
