/**
 * User Progress Utilities for Ai-tool v2
 * 
 * In v2, progress is stored server-side in the database.
 * These utilities provide compatibility with existing components
 * while fetching data from the API.
 */

import { getProgress, getStoredUser } from "../services/api";

const DEFAULT_PROGRESS = {
  currentLevel: "Beginner",
  graduated: false,
  isOnRetry: false,  // True if user failed and is on their second chance
  beginnerAttemptsLeft: 2,  // Legacy field, kept for compatibility
  lockUntil: null,
  levels: {
    Beginner: { score: 0, status: "NOT_STARTED" },
    Intermediate1: { score: 0, status: "LOCKED" },
    Intermediate2: { score: 0, status: "LOCKED" },
    Specialist1: { score: 0, status: "LOCKED" },
    Specialist2: { score: 0, status: "LOCKED" },
  },
};

/**
 * Get user progress from API or cache
 * For synchronous compatibility, returns cached data immediately
 * and updates cache in background
 * 
 * IMPORTANT: Cached progress takes precedence because it's updated
 * when assessments are completed, while user data from login may be stale.
 */
export const getUserProgress = () => {
  // Try to get from cache first
  const user = getStoredUser();
  const cacheKey = user?.email ? `progress:${user.email}` : "progress";
  
  let cached = null;
  try {
    cached = JSON.parse(localStorage.getItem(cacheKey) || "null");
  } catch {
    cached = null;
  }

  // If we have cached progress, prefer it (it's updated after assessments)
  if (cached && cached.levels) {
    // Merge with any user data, but PREFER cached currentLevel
    const userProgress = {
      // Prefer cached currentLevel since it's updated after assessment completion
      currentLevel: cached.currentLevel || user?.current_level || user?.currentLevel || "Beginner",
      graduated: cached.graduated ?? user?.graduated ?? false,
      isOnRetry: cached.isOnRetry ?? user?.is_on_retry ?? user?.isOnRetry ?? false,
      beginnerAttemptsLeft: cached.beginnerAttemptsLeft ?? user?.beginner_attempts_left ?? user?.beginnerAttemptsLeft ?? 2,
      lockUntil: cached.lockUntil || user?.locked_until || user?.lockedUntil || null,
      levels: cached.levels,
    };
    
    return userProgress;
  }

  // If we have user data but no cache, build from user
  if (user) {
    const userProgress = {
      currentLevel: user.current_level || user.currentLevel || "Beginner",
      graduated: user.graduated || false,
      isOnRetry: user.is_on_retry || user.isOnRetry || false,
      beginnerAttemptsLeft: user.beginner_attempts_left || user.beginnerAttemptsLeft || 2,
      lockUntil: user.locked_until || user.lockedUntil || null,
      levels: DEFAULT_PROGRESS.levels,
    };
    
    // Update cache
    localStorage.setItem(cacheKey, JSON.stringify(userProgress));
    
    return userProgress;
  }

  return DEFAULT_PROGRESS;
};

/**
 * Update local progress cache
 * Note: Actual progress updates are handled by the API
 */
export const updateUserProgress = (progress) => {
  const user = getStoredUser();
  const cacheKey = user?.email ? `progress:${user.email}` : "progress";
  localStorage.setItem(cacheKey, JSON.stringify(progress));
};

/**
 * Fetch fresh progress from API and update cache
 */
export const refreshUserProgress = async () => {
  try {
    const result = await getProgress();
    
    if (result.success && result.progress) {
      const user = getStoredUser();
      const cacheKey = user?.email ? `progress:${user.email}` : "progress";
      
      const progress = {
        currentLevel: result.progress.currentLevel,
        graduated: result.progress.graduated,
        isOnRetry: result.progress.isOnRetry || result.progress.is_on_retry || false,
        beginnerAttemptsLeft: result.progress.beginnerAttemptsLeft,
        lockUntil: result.progress.lockedUntil,
        levels: result.progress.levels || DEFAULT_PROGRESS.levels,
      };
      
      localStorage.setItem(cacheKey, JSON.stringify(progress));
      
      return progress;
    }
  } catch (e) {
    console.error("Failed to refresh progress:", e);
  }
  
  return getUserProgress();
};

/**
 * Check if user is locked out
 */
export const isLocked = (progress) => {
  if (!progress?.lockUntil) return false;
  try {
    return Date.now() < new Date(progress.lockUntil).getTime();
  } catch {
    return false;
  }
};

/**
 * Get level status
 */
export const getLevelStatus = (progress, level) => {
  if (!progress?.levels) return "LOCKED";
  return progress.levels[level]?.status || "LOCKED";
};

/**
 * Check if level is accessible
 */
export const canAccessLevel = (progress, level) => {
  const status = getLevelStatus(progress, level);
  return ["CURRENT", "AVAILABLE", "COMPLETED", "NOT_STARTED"].includes(status);
};
