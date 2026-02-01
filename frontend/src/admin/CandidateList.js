import React, { useEffect, useState } from "react";
import {
  Paper,
  Typography,
  Table,
  TableHead,
  TableRow,
  TableCell,
  TableBody,
  Button,
  Chip,
  Box,
  CircularProgress,
  IconButton,
  Tooltip,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import LockOpenIcon from "@mui/icons-material/LockOpen";
import RestartAltIcon from "@mui/icons-material/RestartAlt";
import { getCandidates, unlockCandidate, resetCandidate } from "../services/adminApi";

export default function CandidateList() {
  const navigate = useNavigate();
  const [candidates, setCandidates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [actionLoading, setActionLoading] = useState(null);

  const loadCandidates = async () => {
    setLoading(true);
    const res = await getCandidates();
    if (res && res.success && res.candidates) {
      setCandidates(res.candidates);
      setError("");
    } else {
      setError(res?.error || "Failed to load users");
      setCandidates([]);
    }
    setLoading(false);
  };

  useEffect(() => {
    loadCandidates();
  }, []);

  const handleUnlock = async (userId, email) => {
    if (!window.confirm(`Unlock ${email}?`)) return;
    setActionLoading(userId);
    const res = await unlockCandidate(userId);
    if (res?.success) {
      loadCandidates();
    } else {
      alert(res?.error || "Failed to unlock");
    }
    setActionLoading(null);
  };

  const handleReset = async (userId, email) => {
    if (!window.confirm(`Reset progress for ${email}? This will set them back to Beginner level.`)) return;
    setActionLoading(userId);
    const res = await resetCandidate(userId);
    if (res?.success) {
      loadCandidates();
    } else {
      alert(res?.error || "Failed to reset");
    }
    setActionLoading(null);
  };

  if (loading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 10 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Paper sx={{ p: 3 }}>
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 3 }}>
        <Typography variant="h5" fontWeight={700}>
          Users ({candidates.length})
        </Typography>
        <Button variant="outlined" onClick={loadCandidates}>
          Refresh
        </Button>
      </Box>

      {error && (
        <Typography color="error" sx={{ mb: 2 }}>{error}</Typography>
      )}

      {candidates.length === 0 ? (
        <Typography color="text.secondary">
          No users found. Users will appear here after they sign up.
        </Typography>
      ) : (
        <Table>
          <TableHead>
            <TableRow sx={{ background: "#F9FAFB" }}>
              <TableCell><b>Name</b></TableCell>
              <TableCell><b>Email</b></TableCell>
              <TableCell><b>Current Level</b></TableCell>
              <TableCell><b>Assessments</b></TableCell>
              <TableCell><b>Status</b></TableCell>
              <TableCell><b>Last Activity</b></TableCell>
              <TableCell><b>Actions</b></TableCell>
            </TableRow>
          </TableHead>

          <TableBody>
            {candidates.map((c) => (
              <TableRow key={c.id} hover>
                <TableCell>{c.name}</TableCell>
                <TableCell>{c.email}</TableCell>
                <TableCell>
                  <Chip
                    label={c.currentLevel || "Beginner"}
                    size="small"
                    variant="outlined"
                    color="primary"
                  />
                </TableCell>
                <TableCell>
                  <Typography variant="body2">
                    {c.passedAssessments || 0} / {c.totalAssessments || 0} passed
                  </Typography>
                </TableCell>
                <TableCell>
                  {c.graduated ? (
                    <Chip label="Graduated" color="success" size="small" />
                  ) : c.isLocked ? (
                    <Chip label="Locked" color="error" size="small" />
                  ) : (
                    <Chip label="Active" color="primary" size="small" variant="outlined" />
                  )}
                </TableCell>
                <TableCell>
                  <Typography variant="body2" color="text.secondary">
                    {c.lastActivity ? new Date(c.lastActivity).toLocaleDateString() : "Never"}
                  </Typography>
                </TableCell>
                <TableCell>
                  <Box sx={{ display: "flex", gap: 0.5 }}>
                    <Button
                      variant="text"
                      size="small"
                      onClick={() => navigate(`/admin/history/${c.id}`)}
                    >
                      History
                    </Button>
                    {c.isLocked && (
                      <Tooltip title="Unlock User">
                        <IconButton
                          size="small"
                          color="warning"
                          onClick={() => handleUnlock(c.id, c.email)}
                          disabled={actionLoading === c.id}
                        >
                          {actionLoading === c.id ? <CircularProgress size={16} /> : <LockOpenIcon fontSize="small" />}
                        </IconButton>
                      </Tooltip>
                    )}
                    <Tooltip title="Reset Progress">
                      <IconButton
                        size="small"
                        color="error"
                        onClick={() => handleReset(c.id, c.email)}
                        disabled={actionLoading === c.id}
                      >
                        {actionLoading === c.id ? <CircularProgress size={16} /> : <RestartAltIcon fontSize="small" />}
                      </IconButton>
                    </Tooltip>
                  </Box>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Paper>
  );
}
