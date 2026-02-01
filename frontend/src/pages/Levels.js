import React, { useEffect, useState } from "react";
import {
  Box,
  Paper,
  Typography,
  Chip,
  Fade,
  Button,
  CircularProgress
} from "@mui/material";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import LockIcon from "@mui/icons-material/Lock";
import StarIcon from "@mui/icons-material/Star";
import { useNavigate } from "react-router-dom";

import { getUserProgress, refreshUserProgress, updateUserProgress } from "../utils/userProgress";
import { isLocked as isProgressLocked } from "../utils/userProgress";
import { formatLockDate, checkAndHandleLockExpiry } from "../utils/progressionRules";

export default function Levels() {
  const [animateUnlock, setAnimateUnlock] = useState(false);
  const [progress, setProgress] = useState(getUserProgress());
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  
  // Refresh progress from server on mount and check lock expiry
  useEffect(() => {
    (async () => {
      try {
        const freshProgress = await refreshUserProgress();
        
        // Check if lock has expired - if so, reset to Beginner
        if (checkAndHandleLockExpiry(freshProgress)) {
          console.log("Lock expired - resetting to Beginner");
          updateUserProgress(freshProgress);
        }
        
        setProgress(freshProgress);
      } catch (e) {
        console.warn("Failed to refresh progress:", e);
        
        // Still check lock expiry on local progress
        const localProgress = getUserProgress();
        if (checkAndHandleLockExpiry(localProgress)) {
          updateUserProgress(localProgress);
          setProgress(localProgress);
        }
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const LEVEL_ORDER = [
    "Beginner",
    "Intermediate1",
    "Intermediate2",
    "Specialist1",
    "Specialist2",
  ];

  const levelData = [
    { id: "Beginner", label: "Beginner", order: 1 },
    { id: "Intermediate1", label: "Intermediate 1", order: 2 },
    { id: "Intermediate2", label: "Intermediate 2", order: 3 },
    { id: "Specialist1", label: "Specialist 1", order: 4 },
    { id: "Specialist2", label: "Specialist 2", order: 5 },
  ];

  const currentIndex = LEVEL_ORDER.indexOf(progress.currentLevel);

  // Use currentLevel from server (accounts for demotion correctly)
  // Don't derive from level statuses as old PASSED assessments may still exist
  const firstIncompleteId = progress.graduated ? null : (progress.currentLevel || "Beginner");

  // (Removed deprecated badge helpers)

  useEffect(() => {
    setAnimateUnlock(true);
    const t = setTimeout(() => setAnimateUnlock(false), 1200);
    return () => clearTimeout(t);
  }, [progress.currentLevel]);

  const locked = isProgressLocked(progress);
  return (
    <Box sx={{ p: 4, background: "#F5F6FF", minHeight: "100vh" }}>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Levels Overview
      </Typography>

      <Paper elevation={3} sx={{ p: 4, borderRadius: 3 }}>
        <Typography variant="h6" sx={{ fontWeight: 700, mb: 2 }}>
          Python Levels
        </Typography>

        {locked ? (
          <Paper sx={{ p: 2, mb: 3, border: "1px solid #FCA5A5", background: "#FEF2F2" }}>
            <Typography sx={{ color: "#991B1B", fontWeight: 600 }}>
              🔒 Assessment locked — Time remaining: <b>{formatLockDate(progress)}</b>
            </Typography>
            <Typography sx={{ color: "#991B1B", fontSize: 14, mt: 1 }}>
              You can restart from Beginner after the lock expires.
            </Typography>
          </Paper>
        ) : progress.isOnRetry && progress.currentLevel === "Beginner" ? (
          /* Demoted to Beginner OR first-time Beginner who failed once */
          <Paper sx={{ p: 2, mb: 3, border: "1px solid #FCD34D", background: "#FFFBEB" }}>
            <Typography sx={{ color: "#92400E", fontWeight: 600 }}>
              ⚠️ <b>1/2 attempts remaining</b> at Beginner
            </Typography>
            <Typography sx={{ color: "#92400E", fontSize: 14, mt: 1 }}>
              If you fail again, you'll be locked for 7 days.
            </Typography>
          </Paper>
        ) : progress.isOnRetry ? (
          /* Demoted to higher level - only 1 attempt, no retry */
          <Paper sx={{ p: 2, mb: 3, border: "1px solid #FB923C", background: "#FFF7ED" }}>
            <Typography sx={{ color: "#9A3412", fontWeight: 600 }}>
              ⚠️ <b>1/1 attempt</b> - No retry available
            </Typography>
            <Typography sx={{ color: "#9A3412", fontSize: 14, mt: 1 }}>
              You must pass each level. Failure means 7-day lock.
            </Typography>
          </Paper>
        ) : progress.currentLevel === "Beginner" ? (
          /* First-time Beginner - 2 attempts */
          <Paper sx={{ p: 2, mb: 3, border: "1px solid #86EFAC", background: "#F0FDF4" }}>
            <Typography sx={{ color: "#166534", fontWeight: 600 }}>
              ✓ <b>2/2 attempts</b> at Beginner
            </Typography>
            <Typography sx={{ color: "#166534", fontSize: 14, mt: 1 }}>
              First-time users get 2 attempts at Beginner level.
            </Typography>
          </Paper>
        ) : (
          /* First-time at higher level - 1 attempt only */
          <Paper sx={{ p: 2, mb: 3, border: "1px solid #93C5FD", background: "#EFF6FF" }}>
            <Typography sx={{ color: "#1E40AF", fontWeight: 600 }}>
              <b>1/1 attempt</b> at {progress.currentLevel}
            </Typography>
            <Typography sx={{ color: "#1E40AF", fontSize: 14, mt: 1 }}>
              Higher levels have 1 attempt. Failure demotes you 1 level.
            </Typography>
          </Paper>
        )}

        {/* Levels */}
        {levelData.map((lvl, index) => {
          const isCompleted =
            index < currentIndex || progress.graduated;

          const isCurrent =
            index === currentIndex && !progress.graduated;

          const isLocked =
            index > currentIndex && !progress.graduated;

          const status = progress.levels?.[lvl.id]?.status;
          // isStartable: User can start this level if:
          // - Not locked
          // - This is their current level (from server, accounts for demotion)
          // - Not graduated
          // NOTE: Don't check status !== "COMPLETED" - after demotion, old PASSED assessments still exist
          const isStartable =
            !locked &&
            lvl.id === firstIncompleteId &&
            !progress.graduated;
          const clickable = isStartable;
          return (
            <Fade in timeout={isCurrent ? 900 : 400} key={lvl.id}>
              <Paper
                sx={{
                  p: 3,
                  mb: 2,
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  borderRadius: 2,
                  border: "1px solid #E5E7EB",
                  boxShadow:
                    isCurrent && animateUnlock
                      ? "0px 0px 15px #8C57FF"
                      : "0px 1px 3px rgba(0,0,0,0.1)",
                  cursor: clickable ? "pointer" : "default",
                  opacity: isLocked ? 0.8 : 1
                }}
                onClick={() => {
                  if (clickable) {
                    navigate("/assessment", { state: { level: lvl.id } });
                  }
                }}
              >
                {/* Left */}
                <Box>
                  <Typography sx={{ fontSize: 18, fontWeight: 600 }}>
                    {lvl.label}
                  </Typography>
                  <Typography sx={{ fontSize: 14, color: "gray" }}>
                    Level {lvl.order}
                  </Typography>
                </Box>

                {/* Right */}
                <Box sx={{ display: "flex", alignItems: "center", gap: 2 }}>
                  {status === "COMPLETED" && (
                    <Chip
                      icon={<StarIcon />}
                      label="Completed"
                      sx={{
                        background: "#22c55e",
                        fontWeight: 600,
                        color: "#fff"
                      }}
                    />
                  )}

                  {isCompleted ? (
                    <CheckCircleIcon sx={{ color: "green", fontSize: 30 }} />
                  ) : isLocked ? (
                    <LockIcon sx={{ color: "gray", fontSize: 30 }} />
                  ) : (
                    <>
                      {isStartable ? (
                        <Button
                          variant="contained"
                          size="small"
                          color={progress.isOnRetry ? "warning" : "primary"}
                          onClick={(e) => {
                            e.stopPropagation();
                            navigate("/assessment", { state: { level: lvl.id } });
                          }}
                        >
                          Start
                        </Button>
                      ) : null}
                    </>
                  )}
                </Box>
              </Paper>
            </Fade>
          );
        })}
      </Paper>
    </Box>
  );
}
