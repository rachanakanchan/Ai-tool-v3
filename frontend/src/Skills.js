import React, { useEffect, useState } from "react";
import { Box, Paper, Typography, Button, CircularProgress } from "@mui/material";
import { useNavigate } from "react-router-dom";
import { getUserProgress, refreshUserProgress } from "./utils/userProgress";
import { LEVEL_ORDER } from "./utils/levelUtils";
import { isLocked as isProgressLocked } from "./utils/userProgress";
import { formatLockDate } from "./utils/progressionRules";

export default function Skills() {
  const navigate = useNavigate();
  const [progress, setProgress] = useState(getUserProgress());
  const [loading, setLoading] = useState(true);
  
  // Refresh progress from server on mount
  useEffect(() => {
    (async () => {
      try {
        const freshProgress = await refreshUserProgress();
        setProgress(freshProgress);
      } catch (e) {
        console.warn("Failed to refresh progress:", e);
      } finally {
        setLoading(false);
      }
    })();
  }, []);
  
  const locked = isProgressLocked(progress);

  // Use the actual currentLevel from server (accounts for demotion)
  const isGraduated = progress.graduated;
  const currentLevel = isGraduated
    ? "COMPLETED"
    : (progress.currentLevel || "Beginner");

  const levelStatus =
    isGraduated ? "COMPLETED" : (progress.levels?.[currentLevel]?.status || "NOT_STARTED");

  const buttonText =
    levelStatus === "NOT_STARTED" ? "Start Assessment" : "Continue Assessment";

  return (
    <Box
      sx={{
        minHeight: "100vh",
        background: "linear-gradient(135deg,#EEF2FF,#F8FAFC)",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        px: 2
      }}
    >
      <Paper
        sx={{
          width: 420,
          p: 4,
          borderRadius: 3,
          boxShadow: "0 10px 30px rgba(0,0,0,0.08)"
        }}
      >
        <Typography
          variant="h5"
          fontWeight={700}
          textAlign="center"
        >
          Python Skill Assessment
        </Typography>

        <Typography
          textAlign="center"
          sx={{ mt: 1, color: "text.secondary" }}
        >
          Current Level
        </Typography>

        <Typography
          textAlign="center"
          fontWeight={600}
          sx={{ mt: 0.5 }}
        >
          {currentLevel}
        </Typography>

        {locked ? (
          <Typography
            sx={{ mt: 3, color: "#991B1B", fontWeight: 600, textAlign: "center" }}
          >
            Assessment locked. You can restart from Beginner on {formatLockDate(progress)}.
          </Typography>
        ) : isGraduated ? (
          <Typography
            sx={{
              mt: 3,
              color: "green",
              fontWeight: 600,
              textAlign: "center"
            }}
          >
            🎉 You have successfully graduated!
          </Typography>
        ) : (
          <Typography
            sx={{
              mt: 2,
              fontSize: 14,
              color: "#475569",
              textAlign: "center"
            }}
          >
            Complete this level to unlock the next one.
          </Typography>
        )}

        <Button
          fullWidth
          variant="contained"
          size="large"
          disabled={isGraduated || locked || loading}
          sx={{
            mt: 4,
            py: 1.3,
            fontWeight: 600,
            background: "#4F46E5",
            ":hover": { background: "#4338CA" }
          }}
          onClick={() =>
            navigate("/assessment", {
              state: { level: currentLevel }
            })
          }
        >
          {loading ? <CircularProgress size={24} color="inherit" /> : (isGraduated ? "Completed" : buttonText)}
        </Button>
      </Paper>
    </Box>
  );
}
