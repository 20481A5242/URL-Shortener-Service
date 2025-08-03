import pytest
from app.main import app

@pytest.fixture
def client():
    # This sets up a test client for the Flask app
    with app.test_client() as client:
        yield client

def test_shorten_url_success(client):
    """Test that a valid URL can be shortened successfully."""
    response = client.post(
        '/api/shorten',
        json={'url': 'https://www.example.com'}
    )
    assert response.status_code == 200
    data = response.get_json()
    assert 'short_code' in data
    assert 'short_url' in data
    assert data['short_url'].startswith('http://localhost')
    assert len(data['short_code']) == 6

def test_shorten_url_invalid_url(client):
    """Test that an invalid URL returns a 400 error."""
    response = client.post(
        '/api/shorten',
        json={'url': 'not a valid url'}
    )
    assert response.status_code == 400
    data = response.get_json()
    assert 'error' in data
    assert 'Invalid URL' in data['error']
    
def test_redirect_to_url_success(client):
    """Test that a short code redirects to the original URL and tracks clicks."""
    # First, shorten a URL to get a dynamic short code
    shorten_response = client.post(
        '/api/shorten',
        json={'url': 'https://www.example.com/test-redirect'}
    )
    assert shorten_response.status_code == 200
    shorten_data = shorten_response.get_json()
    short_code = shorten_data['short_code']

    # Now, test the redirect using the new short code
    redirect_response = client.get('/' + short_code)
    assert redirect_response.status_code == 302
    assert redirect_response.location == 'https://www.example.com/test-redirect'
    
    # Check if the click count was incremented
    stats_response_after_redirect = client.get('/api/stats/' + short_code)
    stats_data = stats_response_after_redirect.get_json()
    assert stats_data['clicks'] == 1

def test_redirect_to_url_not_found(client):
    """Test that a non-existent short code returns a 404 error."""
    response = client.get('/nonexistent')
    assert response.status_code == 404
    
def test_stats_endpoint_success(client):
    """Test that the stats endpoint returns the correct data."""
    # First, shorten a URL
    shorten_response = client.post(
        '/api/shorten',
        json={'url': 'https://www.example.com/test-stats'}
    )
    assert shorten_response.status_code == 200
    short_code = shorten_response.get_json()['short_code']
    
    # Test the stats endpoint
    stats_response = client.get('/api/stats/' + short_code)
    assert stats_response.status_code == 200
    stats_data = stats_response.get_json()
    assert stats_data['url'] == 'https://www.example.com/test-stats'
    assert stats_data['clicks'] == 0
    assert 'created_at' in stats_data