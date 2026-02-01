export const LEVEL_ORDER = [
  "Beginner",
  "Intermediate1",
  "Intermediate2",
  "Specialist1",
  "Specialist2",
];

/**
 * Get next level after passing
 */
export const getNextLevel = (currentLevel) => {
  const index = LEVEL_ORDER.indexOf(currentLevel);
  if (index === -1) return null;

  // Last level completed
  if (index === LEVEL_ORDER.length - 1) {
    return "COMPLETED";
  }

  return LEVEL_ORDER[index + 1];
};

/**
 * Get previous level after failure
 */
export const getPreviousLevel = (currentLevel) => {
  const index = LEVEL_ORDER.indexOf(currentLevel);
  if (index <= 0) return "Beginner";
  return LEVEL_ORDER[index - 1];
};
