"""
Unit tests for Flask routes and views.
"""

import pytest


class TestPublicRoutes:
    """Tests for public (unauthenticated) routes."""
    
    def test_index_page(self, client, init_database):
        """Test that index page loads."""
        response = client.get('/')
        assert response.status_code == 200
        assert b'FaceWatch' in response.data or b'Surveillance' in response.data
    
    def test_login_page(self, client, init_database):
        """Test that login page loads."""
        response = client.get('/auth/login')
        assert response.status_code == 200
        assert b'Login' in response.data or b'Sign In' in response.data
    
    def test_register_page(self, client, init_database):
        """Test that registration page loads."""
        response = client.get('/auth/register')
        assert response.status_code == 200
        assert b'Register' in response.data or b'Sign Up' in response.data


class TestAuthRoutes:
    """Tests for authentication routes."""
    
    def test_login_success(self, client, sample_user):
        """Test successful login."""
        response = client.post('/auth/login', data={
            'username': sample_user['username'],
            'password': sample_user['password']
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Should redirect to dashboard after login
        assert b'Dashboard' in response.data or b'Welcome' in response.data
    
    def test_login_wrong_password(self, client, sample_user):
        """Test login with wrong password."""
        response = client.post('/auth/login', data={
            'username': sample_user['username'],
            'password': 'wrongpassword'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'incorrect' in response.data.lower()
    
    def test_login_nonexistent_user(self, client, init_database):
        """Test login with non-existent user."""
        response = client.post('/auth/login', data={
            'username': 'nonexistent',
            'password': 'password123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid' in response.data or b'not found' in response.data.lower() or b'Login' in response.data
    
    def test_logout(self, authenticated_client):
        """Test logout."""
        response = authenticated_client.get('/auth/logout', follow_redirects=True)
        
        assert response.status_code == 200
        # Should redirect to login or index page
        assert b'Login' in response.data or b'logged out' in response.data.lower()
    
    def test_register_new_user(self, client, init_database):
        """Test user registration."""
        response = client.post('/auth/register', data={
            'username': 'newregistereduser',
            'email': 'newuser@test.com',
            'password': 'securepassword123',
            'confirm_password': 'securepassword123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Should either redirect to login or dashboard
        assert b'Login' in response.data or b'Dashboard' in response.data or b'registered' in response.data.lower()


class TestProtectedRoutes:
    """Tests for protected (authenticated) routes."""
    
    def test_dashboard_requires_login(self, client, init_database):
        """Test that dashboard requires authentication."""
        response = client.get('/dashboard', follow_redirects=True)
        
        # Should redirect to login
        assert response.status_code == 200
        assert b'Login' in response.data or b'Sign In' in response.data
    
    def test_dashboard_authenticated(self, authenticated_client):
        """Test dashboard with authenticated user."""
        response = authenticated_client.get('/dashboard')
        
        assert response.status_code == 200
        assert b'Dashboard' in response.data
    
    def test_missing_persons_page(self, authenticated_client):
        """Test missing persons listing page."""
        response = authenticated_client.get('/reports/missing-persons')
        
        assert response.status_code == 200
        assert b'Missing' in response.data
    
    def test_report_missing_page(self, authenticated_client):
        """Test report missing person page."""
        response = authenticated_client.get('/reports/report-missing')
        
        assert response.status_code == 200
        assert b'Report' in response.data or b'form' in response.data.lower()
    
    def test_surveillance_dashboard(self, authenticated_client):
        """Test surveillance dashboard page."""
        response = authenticated_client.get('/surveillance/')
        
        assert response.status_code == 200
        assert b'Surveillance' in response.data or b'Camera' in response.data
    
    def test_cameras_page(self, authenticated_client):
        """Test cameras management page."""
        response = authenticated_client.get('/surveillance/cameras')
        
        assert response.status_code == 200
        assert b'Camera' in response.data
    
    def test_search_page(self, authenticated_client):
        """Test search page."""
        response = authenticated_client.get('/search')
        
        assert response.status_code == 200
        assert b'Search' in response.data
    
    def test_face_search_page(self, authenticated_client):
        """Test face search page."""
        response = authenticated_client.get('/face-search')
        
        assert response.status_code == 200
        assert b'Face' in response.data or b'Search' in response.data
    
    def test_profile_page(self, authenticated_client):
        """Test user profile page."""
        response = authenticated_client.get('/auth/profile')
        
        assert response.status_code == 200
        assert b'Profile' in response.data or b'Account' in response.data


class TestAPIRoutes:
    """Tests for API routes."""
    
    def test_api_missing_persons_list(self, authenticated_client, sample_missing_person):
        """Test API endpoint for listing missing persons."""
        response = authenticated_client.get('/api/missing-persons')
        
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, (list, dict))
    
    def test_api_cameras_list(self, authenticated_client, sample_camera):
        """Test API endpoint for listing cameras."""
        response = authenticated_client.get('/api/cameras')
        
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, (list, dict))
    
    def test_api_alerts_list(self, authenticated_client):
        """Test API endpoint for listing alerts."""
        response = authenticated_client.get('/api/alerts')
        
        assert response.status_code == 200
        data = response.get_json()
        assert isinstance(data, (list, dict))
    
    def test_api_surveillance_status(self, authenticated_client):
        """Test API endpoint for surveillance status."""
        response = authenticated_client.get('/api/surveillance/status')
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'status' in data or 'running' in data or isinstance(data, dict)


class TestErrorPages:
    """Tests for error pages."""
    
    def test_404_page(self, client, init_database):
        """Test 404 error page."""
        response = client.get('/nonexistent-page-that-does-not-exist')
        
        assert response.status_code == 404
        assert b'404' in response.data or b'Not Found' in response.data
    
    def test_invalid_api_endpoint(self, authenticated_client):
        """Test invalid API endpoint returns proper error."""
        response = authenticated_client.get('/api/invalid-endpoint')
        
        assert response.status_code == 404
