const API = "http://127.0.0.1:8000";

// Utility functions
function showAlert(message, type = 'info') {
  const container = document.getElementById('alert');
  if (container) {
    container.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
  }
}

function clearAlert() {
  const container = document.getElementById('alert');
  if (container) {
    container.innerHTML = '';
  }
}

function setLoading(isLoading) {
  const btnText = document.getElementById('btn-text');
  const loading = document.getElementById('loading');
  const submitBtn = document.querySelector('button[type="submit"]');
  
  if (btnText) btnText.style.display = isLoading ? 'none' : 'inline';
  if (loading) loading.style.display = isLoading ? 'inline-block' : 'none';
  if (submitBtn) submitBtn.disabled = isLoading;
}

async function apiCall(url, data = null, method = 'GET') {
  const options = {
    method,
    headers: { 'Content-Type': 'application/json' }
  };
  
  if (data) options.body = JSON.stringify(data);
  
  const currentUser = getCurrentUser();
  if (currentUser?.token) {
    options.headers.Authorization = `Bearer ${currentUser.token}`;
  }
  
  try {
    const response = await fetch(API + url, options);
    
    if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail || 'Something went wrong');
    }
    
    return await response.json();
  } catch (error) {
    console.error('API Error:', error);
    throw error;
  }
}

// Authentication functions
function saveUser(userData, loginMethod = 'password') {
  const user = {
    email: userData.email || getCurrentEmail(),
    token: userData.access_token,
    loginMethod
  };
  localStorage.setItem('user', JSON.stringify(user));
}

function loadUser() {
  const saved = localStorage.getItem('user');
  return saved ? JSON.parse(saved) : null;
}

function getCurrentUser() {
  return loadUser();
}

function getCurrentEmail() {
  const emailInput = document.getElementById('email');
  return emailInput ? emailInput.value : '';
}