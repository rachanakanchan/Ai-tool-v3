import React, { useMemo } from "react";
import {
  Box,
  Typography,
  Paper,
  Button,
  Divider,
  Grid,
  Chip
} from "@mui/material";

const LEVELS = [
  "Beginner",
  "Intermediate 1",
  "Intermediate 2",
  "Specialist 1",
  "Specialist 2",
];

export default function Reports() {

  // 🔥 REAL DATA
  const history = JSON.parse(
    localStorage.getItem("candidate_history") || "[]"
  );

  const analytics = useMemo(() => {
    const levelStats = {};
    const levelFailures = {};
    let totalTime = 0;
    let timeCount = 0;

    LEVELS.forEach(l => {
      levelStats[l] = { score: 0, total: 0 };
      levelFailures[l] = 0;
    });

    history.forEach(h => {
      levelStats[h.level].score += h.score;
      levelStats[h.level].total += h.total;

      if (!h.passed) levelFailures[h.level] += 1;

      if (h.duration) {
        totalTime += h.duration;
        timeCount += 1;
      }
    });

    const avgScores = LEVELS.map(level => {
      const { score, total } = levelStats[level];
      const percent = total ? Math.round((score / total) * 100) : 0;
      return { level, percent };
    });

    const highestFailureLevel =
      Object.entries(levelFailures).sort((a, b) => b[1] - a[1])[0]?.[0] || "N/A";

    const avgCompletionTime =
      timeCount > 0 ? Math.round(totalTime / timeCount / 60) : 0;

    return {
      avgScores,
      avgCompletionTime,
      highestFailureLevel,
      totalAttempts: history.length,
    };
  }, [history]);

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Reports & Analytics
      </Typography>

      <Box sx={{ mb: 2 }}>
        <Chip label="Skill: Python" color="primary" />
      </Box>

      {/* PERFORMANCE METRICS */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          User Performance Metrics
        </Typography>

        <Grid container spacing={4}>
          <Grid item xs={12} md={6}>
            <Typography sx={{ fontWeight: 600, mb: 1 }}>
              Avg Score by Level
            </Typography>

            {analytics.avgScores.map(({ level, percent }) => (
              <Box
                key={level}
                sx={{ display: "flex", justifyContent: "space-between", mb: 1 }}
              >
                <Typography>{level}</Typography>
                <Typography sx={{ fontWeight: 600 }}>
                  {percent}%
                </Typography>
              </Box>
            ))}
          </Grid>

          <Grid item xs={12} md={6}>
            <Typography sx={{ fontWeight: 600, mb: 1 }}>
              Completion Insights
            </Typography>

            <Typography>
              Avg Completion Time: <b>{analytics.avgCompletionTime} mins</b>
            </Typography>

            <Typography>
              Total Attempts: <b>{analytics.totalAttempts}</b>
            </Typography>

            <Typography>
              Highest Failure Level: <b>{analytics.highestFailureLevel}</b>
            </Typography>
          </Grid>
        </Grid>
      </Paper>

      {/* AI ANALYTICS */}
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          AI Analytics
        </Typography>

        <Typography sx={{ mb: 1 }}>
          AI Evaluation Accuracy: <b>94%</b>
        </Typography>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ display: "flex", gap: 2 }}>
          <Button variant="contained">Export PDF</Button>
          <Button variant="outlined">Export CSV</Button>
        </Box>
      </Paper>
    </Box>
  );
}
