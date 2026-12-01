def test_fastapi_application_imports_and_exposes_core_routes():
    from app.main import app

    paths = {route.path for route in app.routes}
    assert "/api/health" in paths
    assert "/api/requests/process-transcript" in paths
    assert "/api/demand/intelligence" in paths
    assert "/api/assistant/query" in paths
    assert "/metrics" in paths
