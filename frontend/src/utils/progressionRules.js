import { getNextLevel, getPreviousLevel } from "./levelUtils";

const DAYS_7_MS = 7 * 24 * 60 * 60 * 1000;

/**
 * Apply PASS result to user progress.
 * - Advance to next level
 * - NOTE: Do NOT reset isOnRetry! Once demoted, user has only 1 attempt per level
 * - Mark as graduated if completed Specialist2
 * 
 * See PROGRESSION_RULES.txt for full documentation.
 */
export function applyPass(progress, level) {
  const next = getNextLevel(level);
  
  // Mark current as completed
  if (!progress.levels[level]) {
    progress.levels[level] = { score: 0, status: "COMPLETED" };
  } else {
    progress.levels[level].status = "COMPLETED";
  }

  // NOTE: Do NOT reset isOnRetry on pass!
  // Once user has failed once (isOnRetry = true), they have only 1 attempt at each level
  // isOnRetry only resets when lock expires (see checkAndHandleLockExpiry)

  if (next === "COMPLETED") {
    progress.graduated = true;
    return progress;
  }
  
  // Unlock next level
  if (!progress.levels[next]) {
    progress.levels[next] = { score: 0, status: "NOT_STARTED" };
  } else {
    progress.levels[next].status = "NOT_STARTED";
  }
  progress.currentLevel = next;
  return progress;
}

/**
 * Apply FAIL result to user progress.
 * 
 * Progression Rules (see PROGRESSION_RULES.txt):
 * - First-time Beginner: 2 attempts (fail once, get retry)
 * - All other levels: 1 attempt only (fail = demote immediately)
 * - After demotion (isOnRetry = true): Only 1 attempt per level
 * - Fail while isOnRetry = true: LOCK for 7 days
 * 
 * Flow:
 * - If isOnRetry = true: Lock for 7 days (used grace failure already)
 * - If isOnRetry = false at Beginner: Stay at Beginner, set isOnRetry = true
 * - If isOnRetry = false at higher level: Demote 1 level, set isOnRetry = true
 */
export function applyFail(progress, level) {
  // Set current level status to FAILED
  if (!progress.levels[level]) {
    progress.levels[level] = { score: 0, status: "FAILED" };
  } else {
    progress.levels[level].status = "FAILED";
  }

  // Check if user has already used their grace failure
  if (progress.isOnRetry) {
    // Already used grace failure - LOCK for 7 days
    // User failed at any level after already failing once before
    progress.lockUntil = new Date(Date.now() + DAYS_7_MS).toISOString();
    // User stays at current level (will reset to Beginner when lock expires)
    return progress;
  }

  // First failure ever - demote 1 level and mark as on retry
  // After this, user has only 1 attempt at each level until graduation or lock
  if (level === "Beginner") {
    // Can't demote below Beginner - stay at Beginner
    // First-time Beginner users get 2 attempts (this is their retry)
    progress.currentLevel = "Beginner";
  } else {
    // Demote to previous level (must pass all levels again from here)
    const prev = getPreviousLevel(level);
    progress.currentLevel = prev;
    
    // Ensure demoted level is unlocked
    if (!progress.levels[prev]) {
      progress.levels[prev] = { score: 0, status: "NOT_STARTED" };
    } else {
      progress.levels[prev].status = "NOT_STARTED";
    }
  }

  // Mark as on retry - no more grace failures until lock+reset!
  progress.isOnRetry = true;
  
  return progress;
}

/**
 * Check if user progress is currently locked.
 */
export function isProgressLocked(progress) {
  if (!progress?.lockUntil) return false;
  try {
    return Date.now() < new Date(progress.lockUntil).getTime();
  } catch {
    return false;
  }
}

/**
 * Check if lock has expired and reset user to Beginner if so.
 * Returns true if lock was expired and user was reset.
 */
export function checkAndHandleLockExpiry(progress) {
  if (!progress?.lockUntil) return false;
  
  try {
    const now = Date.now();
    const until = new Date(progress.lockUntil).getTime();
    
    if (now >= until) {
      // Lock has expired - reset to Beginner with fresh state
      progress.lockUntil = null;
      progress.currentLevel = "Beginner";
      progress.isOnRetry = false;
      progress.graduated = false;
      
      // Reset all levels
      progress.levels = {
        Beginner: { score: 0, status: "NOT_STARTED" },
        Intermediate1: { score: 0, status: "LOCKED" },
        Intermediate2: { score: 0, status: "LOCKED" },
        Specialist1: { score: 0, status: "LOCKED" },
        Specialist2: { score: 0, status: "LOCKED" },
      };
      
      return true;
    }
  } catch {
    // Ignore parsing errors
  }
  
  return false;
}

/**
 * Format remaining lock time for display.
 * Shows "6 days 7 hrs 4 min" style countdown.
 */
export function formatLockDate(progress) {
  if (!progress?.lockUntil) return "";
  
  const lockTime = new Date(progress.lockUntil).getTime();
  const now = Date.now();
  const remaining = lockTime - now;
  
  // If already expired
  if (remaining <= 0) return "soon (refresh page)";
  
  const minutes = Math.floor(remaining / (1000 * 60));
  const hours = Math.floor(remaining / (1000 * 60 * 60));
  const days = Math.floor(remaining / (1000 * 60 * 60 * 24));
  
  // Build human-readable string
  const parts = [];
  
  if (days > 0) {
    parts.push(`${days} day${days > 1 ? 's' : ''}`);
  }
  
  const remainingHours = hours % 24;
  if (remainingHours > 0) {
    parts.push(`${remainingHours} hr${remainingHours > 1 ? 's' : ''}`);
  }
  
  const remainingMinutes = minutes % 60;
  if (remainingMinutes > 0 || parts.length === 0) {
    parts.push(`${remainingMinutes} min`);
  }
  
  return parts.join(' ');
}
