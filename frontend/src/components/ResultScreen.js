import React from "react";
import { Box, Paper, Typography, Button } from "@mui/material";
import { useLocation, useNavigate } from "react-router-dom";

export default function ResultScreen() {
  const navigate = useNavigate();
  const location = useLocation();

  const { score, passed, visibleResults } = location.state || {};

  if (score === undefined) {
    return (
      <Box sx={{ p: 4 }}>
        <Typography>No result found. Please take the assessment.</Typography>
      </Box>
    );
  }

  const totalVisible = visibleResults.length;
  const passedVisible = visibleResults.filter(r => r.passed).length;
  const failedVisible = totalVisible - passedVisible;

  return (
    <Box sx={{ p: 4 }}>
      <Paper sx={{ p: 4, maxWidth: 600, mx: "auto", borderRadius: 3 }}>
        <Typography
          variant="h4"
          sx={{ textAlign: "center", mb: 2 }}
        >
          {passed ? "🎉 Test Passed!" : "❌ Test Failed"}
        </Typography>

        <Typography
          variant="h6"
          sx={{ textAlign: "center", mb: 3 }}
        >
          Final Score: {score}%
        </Typography>

        <Paper sx={{ p: 3, mt: 2, background: "#F8FAFC" }}>
          <Typography variant="h6" sx={{ mb: 1 }}>
            Visible Test Case Summary
          </Typography>

          <Typography>Total Visible Tests: {totalVisible}</Typography>
          <Typography>Passed: {passedVisible}</Typography>
          <Typography>Failed: {failedVisible}</Typography>

          <Typography sx={{ mt: 1, color: "gray", fontSize: 13 }}>
            *Hidden test cases also contribute to final score
          </Typography>
        </Paper>

        <Box sx={{ textAlign: "center", mt: 4 }}>
          {!passed && (
            <Button
              variant="contained"
              sx={{ mr: 2 }}
              onClick={() => navigate("/assessment")}
            >
              Retry Assessment
            </Button>
          )}

          <Button
            variant="outlined"
            onClick={() => navigate("/skills")}
          >
            Go to Skills →
          </Button>
        </Box>
      </Paper>
    </Box>
  );
}
