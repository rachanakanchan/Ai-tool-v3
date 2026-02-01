import React, { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  Divider,
  Button,
  Chip,
  CircularProgress,
  Grid,
} from "@mui/material";
import { useParams, useNavigate } from "react-router-dom";
import { getCandidateHistory, unlockCandidate, resetCandidate } from "../services/adminApi";

export default function CandidateHistory() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [candidate, setCandidate] = useState(null);
  const [assessments, setAssessments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionLoading, setActionLoading] = useState(false);

  const loadData = async () => {
    setLoading(true);
    const res = await getCandidateHistory(id);
    if (res && res.success) {
      setCandidate(res.candidate || null);
      setAssessments(res.assessments || []);
      setError("");
    } else {
      setError(res?.error || "Failed to load history");
      setCandidate(null);
      setAssessments([]);
    }
    setLoading(false);
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const handleUnlock = async () => {
    if (!window.confirm(`Unlock ${candidate?.email}?`)) return;
    setActionLoading(true);
    const res = await unlockCandidate(id);
    if (res?.success) {
      loadData();
    } else {
      alert(res?.error || "Failed to unlock");
    }
    setActionLoading(false);
  };

  const handleReset = async () => {
    if (!window.confirm(`Reset progress for ${candidate?.email}? This will set them back to Beginner level.`)) return;
    setActionLoading(true);
    const res = await resetCandidate(id);
    if (res?.success) {
      loadData();
    } else {
      alert(res?.error || "Failed to reset");
    }
    setActionLoading(false);
  };

  if (loading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 10 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error || !candidate) {
    return (
      <Box sx={{ p: 3 }}>
        <Typography color="error" sx={{ mb: 2 }}>{error || "User not found"}</Typography>
        <Button variant="outlined" onClick={() => navigate("/admin/candidates")}>
          ← Back to Users
        </Button>
      </Box>
    );
  }

  return (
    <Box>
      {/* HEADER */}
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", mb: 3 }}>
        <Box>
          <Typography variant="h5" fontWeight={700}>
            {candidate.name}
          </Typography>
          <Typography color="text.secondary">
            {candidate.email}
          </Typography>
        </Box>
        <Box sx={{ display: "flex", gap: 1 }}>
          {candidate.isLocked && (
            <Button
              variant="contained"
              color="warning"
              onClick={handleUnlock}
              disabled={actionLoading}
            >
              Unlock User
            </Button>
          )}
          <Button
            variant="outlined"
            color="error"
            onClick={handleReset}
            disabled={actionLoading}
          >
            Reset Progress
          </Button>
        </Box>
      </Box>

      {/* USER INFO CARD */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>User Information</Typography>
        <Grid container spacing={3}>
          <Grid item xs={12} sm={3}>
            <Typography variant="body2" color="text.secondary">Current Level</Typography>
            <Chip label={candidate.currentLevel || "Beginner"} color="primary" sx={{ mt: 0.5 }} />
          </Grid>
          <Grid item xs={12} sm={3}>
            <Typography variant="body2" color="text.secondary">Status</Typography>
            <Box sx={{ mt: 0.5 }}>
              {candidate.graduated ? (
                <Chip label="Graduated" color="success" />
              ) : candidate.isLocked ? (
                <Chip label="Locked" color="error" />
              ) : (
                <Chip label="Active" color="primary" variant="outlined" />
              )}
            </Box>
          </Grid>
          <Grid item xs={12} sm={3}>
            <Typography variant="body2" color="text.secondary">Total Assessments</Typography>
            <Typography variant="h6" sx={{ mt: 0.5 }}>{assessments.length}</Typography>
          </Grid>
          <Grid item xs={12} sm={3}>
            <Typography variant="body2" color="text.secondary">Joined</Typography>
            <Typography variant="body1" sx={{ mt: 0.5 }}>
              {candidate.createdAt ? new Date(candidate.createdAt).toLocaleDateString() : "N/A"}
            </Typography>
          </Grid>
        </Grid>
      </Paper>

      {/* ASSESSMENTS HISTORY */}
      <Typography variant="h6" sx={{ mb: 2 }}>Assessment History</Typography>

      {assessments.length === 0 ? (
        <Paper sx={{ p: 3 }}>
          <Typography color="text.secondary">No assessments found for this user.</Typography>
        </Paper>
      ) : (
        assessments.map((assessment, idx) => (
          <Paper key={assessment.id || idx} sx={{ p: 3, mb: 2 }}>
            <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <Box>
                <Typography variant="h6">
                  {assessment.language?.toUpperCase() || "Python"} - {assessment.level}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {assessment.startedAt ? new Date(assessment.startedAt).toLocaleString() : "—"}
                  {assessment.durationMinutes && ` • ${assessment.durationMinutes} mins`}
                </Typography>
              </Box>
              <Box sx={{ textAlign: "right" }}>
                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {assessment.scorePercent ?? assessment.score ?? 0}%
                </Typography>
                <Chip
                  label={assessment.status}
                  size="small"
                  color={
                    assessment.status === "PASSED" ? "success" :
                    assessment.status === "FAILED" ? "error" :
                    "warning"
                  }
                />
              </Box>
            </Box>

            {/* Submissions/Questions if available */}
            {assessment.submissions && assessment.submissions.length > 0 && (
              <>
                <Divider sx={{ my: 2 }} />
                <Typography variant="subtitle2" sx={{ mb: 1 }}>Questions:</Typography>
                {assessment.submissions.map((sub, qIdx) => (
                  <Paper
                    key={sub.id || qIdx}
                    sx={{
                      p: 2,
                      mb: 1,
                      background: sub.passed ? "#ECFDF5" : "#FEE2E2",
                      border: "1px solid",
                      borderColor: sub.passed ? "#10B981" : "#EF4444",
                    }}
                  >
                    <Box sx={{ display: "flex", justifyContent: "space-between" }}>
                      <Typography variant="body2">
                        <b>Q{sub.questionIndex + 1}:</b> {sub.functionName || `Question ${qIdx + 1}`}
                      </Typography>
                      <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
                        <Typography variant="body2">
                          {sub.passedTestCases ?? 0}/{sub.totalTestCases ?? 0} tests
                        </Typography>
                        <Chip
                          label={sub.passed ? "Passed" : "Failed"}
                          size="small"
                          color={sub.passed ? "success" : "error"}
                        />
                      </Box>
                    </Box>
                  </Paper>
                ))}
              </>
            )}
          </Paper>
        ))
      )}

      {/* BACK BUTTON */}
      <Button
        variant="outlined"
        onClick={() => navigate("/admin/candidates")}
        sx={{ mt: 2 }}
      >
        ← Back to Users
      </Button>
    </Box>
  );
}
