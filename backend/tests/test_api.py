import pytest
from fastapi.testclient import TestClient
from backend.config.settings import get_settings

from backend.main import app

@pytest.fixture
def client(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "sqlite_path", str(tmp_path / "test.db"))
    monkeypatch.setattr(settings, "database_url", "")
    monkeypatch.setattr(settings, "data_mode", "demo")
    monkeypatch.setattr(settings, "app_access_token", "")
    with TestClient(app) as instance:
        yield instance


def test_health(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_dashboard_is_labelled_sample_data(client) -> None:
    response = client.get("/api/v1/dashboard")
    assert response.status_code == 200
    payload = response.json()
    assert payload["sample_data"] is True
    assert len(payload["metrics"]) == 4


def test_workspace_and_cross_signal(client):
    data = client.get('/api/v1/workspace').json()
    assert data['metrics']['listings'] == 10
    assert data['sentiment']['total'] == 50
    assert len(data['comparisons']) == 5
    opportunity = next(x for x in data['insights'] if x['title'].startswith('Reliable delivery'))
    assert {'price', 'review'} == {e['kind'] for e in opportunity['evidence']}
    assert all(e['sample_data'] and e['observed_at'] for e in opportunity['evidence'])


def test_scan_alert_report_ask(client):
    before = client.get('/api/v1/workspace').json()
    response = client.post('/api/v1/scans')
    assert response.status_code == 200, response.text
    assert response.json()['inserted_count'] == 10
    after = client.get('/api/v1/workspace').json()
    assert len(after['scans']) == len(before['scans']) + 1
    alert = after['alerts'][0]
    assert client.patch(f'/api/v1/alerts/{alert["id"]}', json={'active': True}).status_code == 200
    assert next(a for a in client.get('/api/v1/workspace').json()['alerts'] if a['id']==alert['id'])['acknowledged'] == 1
    result = client.post('/api/v1/ask', json={'question':'What opportunities should we investigate?'}).json()
    assert result['evidence'] and result['recommendations']
    report = client.post('/api/v1/reports').json()
    assert 'SIMULATED DEMO DATA' in report['content'] and 'Supporting evidence' in report['content']
    assert client.get('/api/v1/reports').json()[0]['id'] == report['id']


def test_catalog_import_dedup_and_validation(client):
    p = {'brand':'Apple','model':'iPhone 15','ram_gb':6,'storage_gb':128}
    record = {'competitor':'Amazon India','product':p,'external_id':'example-new-listing','source_url':'https://example.invalid/price',
              'observed_at':'2026-12-19T10:00:00+00:00','price':58000,'availability':'in_stock'}
    batch = {'observations':[record]}
    assert client.post('/api/v1/import',json=batch).json()['inserted_count'] == 1
    assert client.post('/api/v1/import',json=batch).json()['inserted_count'] == 0
    wrong = {**record,'product':{**p,'storage_gb':512}}
    assert client.post('/api/v1/import',json={'observations':[wrong]}).status_code == 422
    assert client.post('/api/v1/import',json={'observations':[{**record,'mrp':1}]}).status_code == 422
    competitor = client.post('/api/v1/competitors',json={'name':'Example Shop','website':'https://example.invalid'}).json()
    assert client.patch(f'/api/v1/competitors/{competitor["id"]}',json={'active':False}).status_code == 200


def test_live_mode_separates_demo_records(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, 'sqlite_path', str(tmp_path/'mixed.db'))
    monkeypatch.setattr(settings, 'database_url', '')
    monkeypatch.setattr(settings, 'data_mode', 'demo')
    from backend.services.storage import initialize_database, database
    from backend.services.collection import seed_demo
    initialize_database()
    with database() as db:
        seed_demo(db)
    monkeypatch.setattr(settings, 'data_mode', 'live')
    with TestClient(app) as live:
        data = live.get('/api/v1/workspace').json()
        assert not data['sample_data'] and data['metrics']['listings'] == 0 and data['sentiment']['total'] == 0
        assert live.post('/api/v1/scans').status_code == 422
        p={'brand':'Apple','model':'iPhone 15','ram_gb':6,'storage_gb':128}
        sample={'competitor':'Amazon India','product':p,'external_id':'demo-0-0','source_url':'https://example.invalid/price','observed_at':'2026-12-19T10:00:00+00:00','price':58000}
        assert live.post('/api/v1/import',json={'observations':[sample]}).status_code == 422


def test_structured_llm_evidence_validation(client, monkeypatch):
    import json
    import httpx
    monkeypatch.setattr(get_settings(), 'llm_api_key', 'test-only')
    data = client.get('/api/v1/workspace').json()
    eid = data['comparisons'][0]['listings'][0]['evidence']['id']
    calls = []
    def fake_post(url, **kwargs):
        calls.append(kwargs['json'])
        output = {'answer':'Observed price evidence','interpretation':'Test interpretation','recommendations':['Test action'], 'evidence_ids':[eid]}
        return httpx.Response(200, request=httpx.Request('POST',url), json={'choices':[{'message':{'content':json.dumps(output)}}]})
    monkeypatch.setattr('backend.services.intelligence.httpx.post', fake_post)
    # Test the adapter directly so patching the provider's HTTP client can't affect TestClient.
    from backend.services.intelligence import answer_question
    result = answer_question('Pricing advantage?',data,True)
    assert result['engine']=='LLM synthesis' and result['evidence'][0]['id']==eid
    assert calls[0]['response_format']['json_schema']['strict']


def test_public_demo_restricts_catalog_writes(client, monkeypatch):
    monkeypatch.setattr(get_settings(), 'app_env', 'public_demo')
    assert client.get('/api/v1/settings').json()['public_demo'] is True
    assert client.get('/api/v1/workspace').status_code == 200
    assert client.post('/api/v1/scans').status_code == 200
    assert client.post('/api/v1/import', json={'observations': [], 'reviews': []}).status_code == 403
    assert client.post('/api/v1/competitors', json={'name': 'Example', 'website':'https://example.invalid'}).status_code == 403
