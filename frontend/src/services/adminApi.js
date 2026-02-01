/**
 * Admin API Service for Ai-tool v2
 * Handles all admin-specific API calls with JWT authentication
 */

const API_BASE = "http://127.0.0.1:5000/api";

/**
 * Get stored auth token
 */
const getToken = () => {
  return localStorage.getItem("token");
};

/**
 * Make authenticated admin API request
 */
async function adminRequest(endpoint, options = {}) {
  const token = getToken();
  
  if (!token) {
    return { success: false, error: "Not authenticated" };
  }
  
  const headers = {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
    ...options.headers,
  };
  
  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });
    
    const data = await response.json();
    
    if (response.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      window.location.href = "/admin-login";
      return { success: false, error: "Session expired" };
    }
    
    if (response.status === 403) {
      return { success: false, error: "Admin access required" };
    }
    
    return data;
  } catch (error) {
    console.error("Admin API Error:", error);
    return { success: false, error: error.message };
  }
}

// ============================================================================
// ADMIN AUTH
// ============================================================================

export async function adminLogin(email, password) {
  try {
    const response = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    
    const data = await response.json();
    
    if (data.success && data.token) {
      // Verify it's an admin
      if (data.user?.role !== "admin") {
        return { success: false, error: "Not an admin account" };
      }
      
      localStorage.setItem("token", data.token);
      localStorage.setItem("user", JSON.stringify(data.user));
      localStorage.setItem("admin", JSON.stringify({ email: data.user.email }));
    }
    
    return data;
  } catch (error) {
    return { success: false, error: error.message };
  }
}

export async function adminSignup(name, email, password) {
  try {
    const response = await fetch(`${API_BASE}/auth/signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password, role: "admin" }),
    });
    
    return response.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

export function adminLogout() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  localStorage.removeItem("admin");
  window.location.href = "/admin-login";
}

export function isAdminAuthenticated() {
  const token = localStorage.getItem("token");
  const user = JSON.parse(localStorage.getItem("user") || "null");
  return token && user?.role === "admin";
}

// ============================================================================
// DASHBOARD
// ============================================================================

export async function getDashboard() {
  return adminRequest("/admin/dashboard");
}

export async function getStats() {
  return adminRequest("/admin/dashboard");
}

// ============================================================================
// CANDIDATES
// ============================================================================

export async function getCandidates() {
  return adminRequest("/admin/candidates");
}

export async function getCandidate(userId) {
  return adminRequest(`/admin/candidates/${userId}`);
}

export async function getCandidateHistory(userId) {
  return adminRequest(`/admin/candidates/${userId}`);
}

export async function unlockCandidate(userId) {
  return adminRequest(`/admin/candidates/${userId}/unlock`, {
    method: "POST",
  });
}

export async function resetCandidate(userId) {
  return adminRequest(`/admin/candidates/${userId}/reset`, {
    method: "POST",
  });
}

// ============================================================================
// REPORTS
// ============================================================================

export async function getSummaryReport() {
  return adminRequest("/admin/reports/summary");
}

// ============================================================================
// QUESTIONS
// ============================================================================

export async function getQuestionSets() {
  return adminRequest("/admin/questions/sets");
}

export async function deactivateQuestionSet(setId) {
  return adminRequest(`/admin/questions/sets/${setId}/deactivate`, {
    method: "POST",
  });
}

// ============================================================================
// QUESTION POOL (v3)
// ============================================================================

/**
 * Get question pool status for all languages/levels
 */
export async function getPoolStatus() {
  return adminRequest("/admin/questions/pool-status");
}

/**
 * Get all questions in the pool with optional filters
 */
export async function getPoolQuestions(language = null, level = null) {
  let endpoint = "/admin/questions/pool?include_metrics=true";
  if (language) endpoint += `&language=${language}`;
  if (level) endpoint += `&level=${level}`;
  return adminRequest(endpoint);
}

/**
 * Get a specific pool question
 */
export async function getPoolQuestion(questionId) {
  return adminRequest(`/admin/questions/pool/${questionId}`);
}

/**
 * Toggle a pool question active/inactive
 */
export async function togglePoolQuestion(questionId) {
  return adminRequest(`/admin/questions/pool/${questionId}/toggle`, {
    method: "POST",
  });
}

/**
 * Generate questions for the pool
 */
export async function generatePoolQuestions(language, level, count) {
  return adminRequest("/admin/questions/generate-pool", {
    method: "POST",
    body: JSON.stringify({ language, level, count }),
  });
}

// ============================================================================
// LEGACY COMPATIBILITY
// ============================================================================

/**
 * Sync user to backend (legacy - now handled by auth)
 */
export async function syncUser(name, email, password) {
  // This is now handled by the signup endpoint
  return { success: true };
}

/**
 * Post assessment result (legacy - now handled by complete endpoint)
 */
export async function postAssessment(payload) {
  // This is now handled by the assessment complete endpoint
  return { success: true };
}
