import React, { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  Button,
  Divider,
  Grid,
  Chip,
  CircularProgress,
  Table,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
} from "@mui/material";
import { getSummaryReport } from "../services/adminApi";

export default function Reports() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [report, setReport] = useState(null);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const res = await getSummaryReport();
      if (cancelled) return;
      if (res && res.success && res.report) {
        setReport(res.report);
      } else {
        setError(res?.error || "Failed to load report");
      }
      setLoading(false);
    })();
    return () => { cancelled = true; };
  }, []);

  const handleExport = (format) => {
    // Simple export functionality
    if (!report) return;
    
    const data = {
      generatedAt: new Date().toISOString(),
      levelStats: report.levelStats,
      weeklyTrend: report.weeklyTrend,
    };
    
    if (format === "json") {
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `report-${new Date().toISOString().split("T")[0]}.json`;
      a.click();
    } else if (format === "csv") {
      let csv = "Level,Total Attempts,Passed,Pass Rate,Avg Score,Avg Time (mins)\n";
      report.levelStats?.forEach(stat => {
        csv += `${stat.level},${stat.totalAttempts},${stat.passed},${stat.passRate}%,${stat.avgScore}%,${stat.avgTimeMinutes}\n`;
      });
      const blob = new Blob([csv], { type: "text/csv" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `report-${new Date().toISOString().split("T")[0]}.csv`;
      a.click();
    }
  };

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

  const { levelStats = [], weeklyTrend = [] } = report || {};

  // Calculate totals
  const totalAttempts = levelStats.reduce((sum, s) => sum + (s.totalAttempts || 0), 0);
  const totalPassed = levelStats.reduce((sum, s) => sum + (s.passed || 0), 0);
  const overallPassRate = totalAttempts > 0 ? Math.round((totalPassed / totalAttempts) * 100) : 0;

  // Find most challenging level
  const mostChallengingLevel = levelStats.length > 0
    ? levelStats.reduce((min, s) => (s.passRate < min.passRate ? s : min), levelStats[0])
    : null;

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Reports & Analytics
      </Typography>

      <Box sx={{ mb: 2 }}>
        <Chip label="Skill: Python" color="primary" />
      </Box>

      {/* SUMMARY CARDS */}
      <Grid container spacing={3} sx={{ mb: 3 }}>
        <Grid item xs={12} sm={3}>
          <Paper sx={{ p: 3, textAlign: "center" }}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#4F46E5" }}>
              {totalAttempts}
            </Typography>
            <Typography color="text.secondary">Total Attempts</Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Paper sx={{ p: 3, textAlign: "center" }}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#10B981" }}>
              {totalPassed}
            </Typography>
            <Typography color="text.secondary">Passed</Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Paper sx={{ p: 3, textAlign: "center" }}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#6366F1" }}>
              {overallPassRate}%
            </Typography>
            <Typography color="text.secondary">Pass Rate</Typography>
          </Paper>
        </Grid>
        <Grid item xs={12} sm={3}>
          <Paper sx={{ p: 3, textAlign: "center" }}>
            <Typography variant="h3" sx={{ fontWeight: 700, color: "#F59E0B" }}>
              {mostChallengingLevel?.level?.split(" ")[0] || "N/A"}
            </Typography>
            <Typography color="text.secondary">Most Challenging</Typography>
          </Paper>
        </Grid>
      </Grid>

      {/* LEVEL STATS TABLE */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Performance by Level
        </Typography>

        {levelStats.length === 0 ? (
          <Typography color="text.secondary">No assessment data available yet.</Typography>
        ) : (
          <Table>
            <TableHead>
              <TableRow sx={{ background: "#F9FAFB" }}>
                <TableCell><b>Level</b></TableCell>
                <TableCell align="center"><b>Attempts</b></TableCell>
                <TableCell align="center"><b>Passed</b></TableCell>
                <TableCell align="center"><b>Pass Rate</b></TableCell>
                <TableCell align="center"><b>Avg Score</b></TableCell>
                <TableCell align="center"><b>Avg Time</b></TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {levelStats.map((stat) => (
                <TableRow key={stat.level} hover>
                  <TableCell>
                    <Chip label={stat.level} size="small" variant="outlined" />
                  </TableCell>
                  <TableCell align="center">{stat.totalAttempts}</TableCell>
                  <TableCell align="center">{stat.passed}</TableCell>
                  <TableCell align="center">
                    <Chip
                      label={`${stat.passRate}%`}
                      size="small"
                      color={stat.passRate >= 70 ? "success" : stat.passRate >= 40 ? "warning" : "error"}
                    />
                  </TableCell>
                  <TableCell align="center">{stat.avgScore}%</TableCell>
                  <TableCell align="center">{stat.avgTimeMinutes} mins</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>

      {/* WEEKLY TREND */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Weekly Activity (Last 7 Days)
        </Typography>

        {weeklyTrend.length === 0 ? (
          <Typography color="text.secondary">No recent activity.</Typography>
        ) : (
          <Box sx={{ display: "flex", gap: 1, justifyContent: "space-between" }}>
            {weeklyTrend.map((day) => (
              <Paper
                key={day.date}
                sx={{
                  p: 2,
                  flex: 1,
                  textAlign: "center",
                  background: day.assessments > 0 ? "#EEF2FF" : "#F9FAFB",
                }}
              >
                <Typography variant="h5" sx={{ fontWeight: 700, color: "#4F46E5" }}>
                  {day.assessments}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {new Date(day.date).toLocaleDateString("en-US", { weekday: "short" })}
                </Typography>
              </Paper>
            ))}
          </Box>
        )}
      </Paper>

      {/* EXPORT */}
      <Paper sx={{ p: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Export Report
        </Typography>

        <Divider sx={{ my: 2 }} />

        <Box sx={{ display: "flex", gap: 2 }}>
          <Button variant="contained" onClick={() => handleExport("csv")}>
            Export CSV
          </Button>
          <Button variant="outlined" onClick={() => handleExport("json")}>
            Export JSON
          </Button>
        </Box>
      </Paper>
    </Box>
  );
}
