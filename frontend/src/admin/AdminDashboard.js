import React, { useEffect, useState } from "react";
import { Box, Typography, Paper, Grid, CircularProgress, Chip } from "@mui/material";
import { getDashboard } from "../services/adminApi";

export default function AdminDashboard() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [dashboard, setDashboard] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const res = await getDashboard();
      if (cancelled) return;
      if (res && res.success && res.dashboard) {
        setDashboard(res.dashboard);
      } else {
        setError(res?.error || "Failed to load dashboard");
      }
      setLoading(false);
    })();
    return () => { cancelled = true; };
  }, []);

  if (loading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 10 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Box sx={{ p: 3 }}>
        <Typography color="error">{error}</Typography>
      </Box>
    );
  }

  const {
    totalCandidates = 0,
    graduatedCandidates = 0,
    assessmentsToday = 0,
    passRateByLevel = {},
    mostFailedLevel = "N/A",
    avgCompletionTime = "N/A",
    recentAssessments = []
  } = dashboard || {};

  // Calculate overall pass rate
  const passRates = Object.values(passRateByLevel);
  const overallPassRate = passRates.length > 0
    ? Math.round(passRates.reduce((a, b) => a + b, 0) / passRates.length)
    : 0;

  return (
    <Box>
      {/* PAGE TITLE */}
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Dashboard
      </Typography>

      {/* ================= PLATFORM OVERVIEW ================= */}
      <Paper
        sx={{
          p: 3,
          mb: 3,
          borderRadius: 2,
          background: "#fff",
          boxShadow: "0 4px 12px rgba(0,0,0,0.05)",
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
          Platform Overview
        </Typography>

        <Grid container spacing={4}>
          <Grid item xs={12} sm={3}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#4F46E5" }}>
              {totalCandidates}
            </Typography>
            <Typography color="text.secondary">Total Candidates</Typography>
          </Grid>

          <Grid item xs={12} sm={3}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#10B981" }}>
              {graduatedCandidates}
            </Typography>
            <Typography color="text.secondary">Graduated</Typography>
          </Grid>

          <Grid item xs={12} sm={3}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#F59E0B" }}>
              {assessmentsToday}
            </Typography>
            <Typography color="text.secondary">Assessments Today</Typography>
          </Grid>

          <Grid item xs={12} sm={3}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#6366F1" }}>
              {overallPassRate}%
            </Typography>
            <Typography color="text.secondary">Avg Pass Rate</Typography>
          </Grid>
        </Grid>
      </Paper>

      {/* ================= PASS RATE BY LEVEL ================= */}
      <Paper
        sx={{
          p: 3,
          mb: 3,
          borderRadius: 2,
          background: "#fff",
          boxShadow: "0 4px 12px rgba(0,0,0,0.05)",
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
          Pass Rate by Level
        </Typography>

        <Grid container spacing={2}>
          {Object.entries(passRateByLevel).map(([level, rate]) => (
            <Grid item xs={12} sm={6} md={2.4} key={level}>
              <Paper
                sx={{
                  p: 2,
                  textAlign: "center",
                  background: rate >= 70 ? "#ECFDF5" : rate >= 40 ? "#FEF3C7" : "#FEE2E2",
                  border: "1px solid",
                  borderColor: rate >= 70 ? "#10B981" : rate >= 40 ? "#F59E0B" : "#EF4444",
                }}
              >
                <Typography variant="h4" sx={{ fontWeight: 700 }}>
                  {rate}%
                </Typography>
                <Typography variant="body2" sx={{ fontWeight: 500 }}>
                  {level}
                </Typography>
              </Paper>
            </Grid>
          ))}
        </Grid>

        <Box sx={{ mt: 2, display: "flex", gap: 2, flexWrap: "wrap" }}>
          <Typography variant="body2">
            <b>Most Failed Level:</b> {mostFailedLevel || "N/A"}
          </Typography>
          <Typography variant="body2">
            <b>Avg Completion Time:</b> {avgCompletionTime}
          </Typography>
        </Box>
      </Paper>

      {/* ================= RECENT ASSESSMENTS ================= */}
      <Paper
        sx={{
          p: 3,
          borderRadius: 2,
          background: "#fff",
          boxShadow: "0 4px 12px rgba(0,0,0,0.05)",
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
          Recent Assessments
        </Typography>

        {recentAssessments.length === 0 ? (
          <Typography color="text.secondary">No recent assessments</Typography>
        ) : (
          <Box sx={{ display: "flex", flexDirection: "column", gap: 1 }}>
            {recentAssessments.slice(0, 10).map((a, idx) => (
              <Box
                key={a.id || idx}
                sx={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  p: 1.5,
                  borderRadius: 1,
                  background: "#F9FAFB",
                  "&:hover": { background: "#F3F4F6" },
                }}
              >
                <Box>
                  <Typography variant="body2" sx={{ fontWeight: 500 }}>
                    User #{a.userId} • {a.level}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {a.startedAt ? new Date(a.startedAt).toLocaleString() : "—"}
                  </Typography>
                </Box>
                <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {a.score ?? 0}%
                  </Typography>
                  <Chip
                    label={a.status}
                    size="small"
                    color={
                      a.status === "PASSED" ? "success" :
                      a.status === "FAILED" ? "error" :
                      "warning"
                    }
                  />
                </Box>
              </Box>
            ))}
          </Box>
        )}
      </Paper>
    </Box>
  );
}
