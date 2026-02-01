/**
 * API Service for Ai-tool v2
 * Handles all API calls with JWT authentication
 */

const API_BASE = "http://127.0.0.1:5000/api";

/**
 * Get stored auth token
 */
export const getToken = () => {
  return localStorage.getItem("token");
};

/**
 * Get stored user
 */
export const getStoredUser = () => {
  try {
    return JSON.parse(localStorage.getItem("user") || "null");
  } catch {
    return null;
  }
};

/**
 * Set auth data
 */
export const setAuthData = (token, user) => {
  localStorage.setItem("token", token);
  localStorage.setItem("user", JSON.stringify(user));
};

/**
 * Clear auth data
 */
export const clearAuthData = () => {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
};

/**
 * Check if user is authenticated
 */
export const isAuthenticated = () => {
  return !!getToken();
};

/**
 * Make authenticated API request
 */
async function apiRequest(endpoint, options = {}) {
  const token = getToken();
  
  const headers = {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...options.headers,
  };
  
  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    });
    
    const data = await response.json();
    
    // Handle 401 - clear auth and redirect
    if (response.status === 401) {
      clearAuthData();
      window.location.href = "/login";
      return { success: false, error: "Session expired" };
    }
    
    return data;
  } catch (error) {
    console.error("API Error:", error);
    return { success: false, error: error.message };
  }
}

// ============================================================================
// AUTH API
// ============================================================================

export async function signup(name, email, password) {
  return apiRequest("/auth/signup", {
    method: "POST",
    body: JSON.stringify({ name, email, password }),
  });
}

export async function login(email, password) {
  const result = await apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  
  if (result.success && result.token) {
    setAuthData(result.token, result.user);
  }
  
  return result;
}

export async function logout() {
  clearAuthData();
  window.location.href = "/login";
}

export async function getProfile() {
  return apiRequest("/auth/me");
}

export async function updateProfile(data) {
  return apiRequest("/auth/me", {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function getProgress() {
  return apiRequest("/auth/progress");
}

// ============================================================================
// QUESTIONS API
// ============================================================================

export async function generateQuestions(language, level, useAgentic = false) {
  return apiRequest("/questions/generate", {
    method: "POST",
    body: JSON.stringify({ language, level, use_agentic: useAgentic }),
  });
}

export async function getActiveQuestions(language, level) {
  return apiRequest(`/questions/active/${language}/${level}`);
}

export async function getQuestionSet(setId) {
  return apiRequest(`/questions/${setId}`);
}

export async function getQuestion(setId, index) {
  return apiRequest(`/questions/${setId}/question/${index}`);
}

// ============================================================================
// ASSESSMENTS API
// ============================================================================

export async function startAssessment(language, level, useAgentic = true) {
  /**
   * Start a new assessment with fresh AI-generated questions.
   * 
   * This triggers agentic AI question generation:
   * 1. Agent recalls past mistakes
   * 2. Generates unique questions for this user
   * 3. Verifies each solution by executing code
   * 4. Returns the assessment with all questions
   * 
   * Returns: {
   *   success: boolean,
   *   assessment: object,
   *   questionSetId: number,
   *   setIdentifier: string (e.g., "john-python-Beginner-20251221_141523"),
   *   questions: array,
   *   generationMetadata: object
   * }
   */
  return apiRequest("/assessments/start", {
    method: "POST",
    body: JSON.stringify({ language, level, use_agentic: useAgentic }),
  });
}

/**
 * Transform backend question format to frontend format
 */
function transformQuestion(q) {
  // Check if backend already sent visibleTestCases (pool-based questions)
  let visibleTestCases = [];
  
  if (q.visibleTestCases && q.visibleTestCases.length > 0) {
    // Use backend's visibleTestCases directly (pool-based)
    visibleTestCases = q.visibleTestCases.map(tc => ({
      input: parseInputValue(tc.input || tc.input_value),
      output: tc.output || tc.expected_output,
    }));
  } else {
    // Transform test_cases to visibleTestCases format (legacy)
    const testCases = q.test_cases || [];
    visibleTestCases = testCases
      .filter(tc => tc.visible)
      .map(tc => ({
        input: parseInputValue(tc.input),
        output: tc.output || tc.expected_output,
      }));
    
    // If no visible test cases, use sample input/output
    if (visibleTestCases.length === 0 && (q.sample_input || q.sampleInput)) {
      visibleTestCases.push({
        input: parseInputValue(q.sample_input || q.sampleInput),
        output: q.sample_output || q.sampleOutput,
      });
    }
  }
  
  const testCases = q.test_cases || [];
  
  return {
    // Original fields preserved
    ...q,
    // Frontend-expected camelCase fields
    questionText: q.question_text || q.questionText || "",
    function: q.function_name || q.function || "solve",
    visibleTestCases: visibleTestCases,
    hiddenTestCases: testCases.filter(tc => !tc.visible).map(tc => ({
      input: parseInputValue(tc.input),
      output: tc.output || tc.expected_output,
    })),
  };
}

/**
 * Parse input value from string to appropriate type
 * IMPORTANT: Try JSON.parse FIRST to handle lists/objects correctly
 */
function parseInputValue(input) {
  if (typeof input !== 'string') return input;
  
  const trimmed = input.trim();
  
  // FIRST: Try to parse as JSON (handles lists like "[1,2,3]" and objects)
  try {
    return JSON.parse(trimmed);
  } catch {
    // Not valid JSON, continue to other parsing
  }
  
  // If it looks like a list but failed JSON parse, it might be malformed
  // Return as-is rather than splitting incorrectly
  if (trimmed.startsWith('[') || trimmed.startsWith('{')) {
    return trimmed;
  }
  
  // Try to parse comma-separated values as multiple arguments (e.g., "3, 5")
  if (trimmed.includes(',')) {
    return trimmed.split(',').map(s => {
      const part = s.trim();
      // Try to parse as number
      const num = Number(part);
      if (!isNaN(num) && part !== '') return num;
      // Try to parse as JSON (for strings like "'hello'")
      try { return JSON.parse(part); } catch { return part; }
    });
  }
  
  // Single value - try as number first
  const num = Number(trimmed);
  if (!isNaN(num) && trimmed !== '') return num;
  
  return trimmed;
}

/**
 * Start assessment with streaming progress updates.
 * Returns an EventSource for real-time progress.
 * 
 * @param {string} language - 'python' or 'sql'
 * @param {string} level - Difficulty level
 * @param {function} onProgress - Callback for progress events
 * @param {function} onComplete - Callback when generation completes
 * @param {function} onError - Callback for errors
 */
export async function startAssessmentWithProgress(language, level, onProgress, onComplete, onError) {
  const token = getToken();
  
  try {
    // Make initial request to start generation
    const response = await fetch(`${API_BASE}/assessments/generate-stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ language, level, use_agentic: true }),
    });
    
    if (!response.ok) {
      const error = await response.json();
      onError(error.error || "Failed to start generation");
      return;
    }
    
    // Read the stream
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    
    while (true) {
      const { done, value } = await reader.read();
      
      if (done) break;
      
      buffer += decoder.decode(value, { stream: true });
      
      // Process complete events from buffer
      const lines = buffer.split("\n\n");
      buffer = lines.pop() || "";  // Keep incomplete event in buffer
      
      for (const line of lines) {
        if (line.startsWith("data: ")) {
          try {
            const eventData = JSON.parse(line.slice(6));
            
            if (eventData.type === "RESULT") {
              // Transform questions to frontend format
              const result = eventData.data;
              if (result.questions) {
                result.questions = result.questions.map(transformQuestion);
              }
              onComplete(result);
            } else if (eventData.type === "ERROR") {
              onError(eventData.data?.error || "Generation failed");
            } else if (eventData.type !== "HEARTBEAT") {
              onProgress(eventData);
            }
          } catch (e) {
            console.warn("Failed to parse SSE event:", e);
          }
        }
      }
    }
  } catch (error) {
    console.error("Stream error:", error);
    onError(error.message || "Connection failed");
  }
}

export async function runCode(assessmentId, questionIndex, code) {
  return apiRequest(`/assessments/${assessmentId}/run`, {
    method: "POST",
    body: JSON.stringify({ questionIndex, code }),
  });
}

export async function submitQuestion(assessmentId, questionIndex, code) {
  return apiRequest(`/assessments/${assessmentId}/submit-question`, {
    method: "POST",
    body: JSON.stringify({ questionIndex, code }),
  });
}

export async function completeAssessment(assessmentId, answers) {
  return apiRequest(`/assessments/${assessmentId}/complete`, {
    method: "POST",
    body: JSON.stringify({ answers }),
  });
}

export async function getAssessmentHistory() {
  return apiRequest("/assessments/history");
}

export async function getAssessment(assessmentId) {
  return apiRequest(`/assessments/${assessmentId}`);
}

// ============================================================================
// LEGACY COMPATIBILITY - For existing frontend components
// These functions call the legacy backend endpoints for v1 component compatibility
// ============================================================================

/**
 * Fetch question using legacy endpoint
 */
export async function fetchQuestion(level, index = 0) {
  try {
    const res = await fetch(
      `${API_BASE}/question?level=${encodeURIComponent(level)}&index=${index}`
    );
    const data = await res.json();
    if (data.success) {
      return {
        success: true,
        question: data.question,
        totalQuestions: 5,
      };
    }
    return { success: false, error: data.error || "Failed to fetch question" };
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Run code using legacy endpoint (DEPRECATED - use runCodeForAssessment instead)
 */
export async function runCodeLegacy(level, code, index = 0) {
  try {
    const res = await fetch(`${API_BASE}/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level, code, index }),
    });
    return res.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Run code for a specific assessment (pool-based)
 * This uses the correct question from the user's assessment.
 */
export async function runCodeForAssessment(assessmentId, questionIndex, code, poolQuestionId = null) {
  const token = getToken();
  try {
    const res = await fetch(`${API_BASE}/assessments/${assessmentId}/run`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        questionIndex,
        code,
        poolQuestionId,
      }),
    });
    return res.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Run code with custom input for a specific assessment (pool-based)
 */
export async function runCustomForAssessment(assessmentId, questionIndex, code, customInput, poolQuestionId = null) {
  const token = getToken();
  try {
    const res = await fetch(`${API_BASE}/assessments/${assessmentId}/run-custom`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        questionIndex,
        code,
        custom_input: customInput,
        poolQuestionId,
      }),
    });
    return res.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Run code with custom input using legacy endpoint (DEPRECATED)
 */
export async function runCustom(level, code, inputArgs, index = 0) {
  try {
    const res = await fetch(`${API_BASE}/run-custom`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level, code, input: inputArgs, index }),
    });
    return res.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Submit code using legacy endpoint
 */
export async function submitCode(level, code, index = 0) {
  try {
    const res = await fetch(`${API_BASE}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ level, code, index }),
    });
    return res.json();
  } catch (error) {
    return { success: false, error: error.message };
  }
}

/**
 * Submit entire level using legacy endpoint
 */
export async function submitLevel(level, answers) {
  // DEPRECATED - use completeAssessment instead
  // Kept for backward compatibility
  return apiRequest("/submit-level", {
    method: "POST",
    body: JSON.stringify({ level, answers }),
  });
}
