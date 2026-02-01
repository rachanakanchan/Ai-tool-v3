import React, { useState, useEffect, useCallback } from "react";
import {
  Box,
  Typography,
  Paper,
  Grid,
  Button,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  CircularProgress,
  Alert,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  LinearProgress,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
} from "@mui/material";
import {
  getPoolStatus,
  getPoolQuestions,
  generatePoolQuestions,
  togglePoolQuestion,
} from "../services/adminApi";

const LEVELS = ["Beginner", "Intermediate1", "Intermediate2", "Specialist1", "Specialist2"];
const LANGUAGES = ["python", "sql"];

export default function QuestionPool() {
  const [poolStatus, setPoolStatus] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);

  // Filters
  const [selectedLanguage, setSelectedLanguage] = useState("python");
  const [selectedLevel, setSelectedLevel] = useState("Beginner");

  // Generate dialog
  const [generateDialogOpen, setGenerateDialogOpen] = useState(false);
  const [generateCount, setGenerateCount] = useState(10);
  const [generateLevel, setGenerateLevel] = useState("Beginner");

  // Load pool status
  const loadPoolStatus = useCallback(async () => {
    try {
      const result = await getPoolStatus();
      if (result.success) {
        setPoolStatus(result.poolStatus);
      } else {
        setError(result.error || "Failed to load pool status");
      }
    } catch (err) {
      setError(err.message);
    }
  }, []);

  // Load questions
  const loadQuestions = useCallback(async () => {
    setLoading(true);
    try {
      const result = await getPoolQuestions(selectedLanguage, selectedLevel);
      if (result.success) {
        setQuestions(result.questions || []);
      } else {
        setError(result.error || "Failed to load questions");
      }
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }, [selectedLanguage, selectedLevel]);

  useEffect(() => {
    loadPoolStatus();
  }, [loadPoolStatus]);

  useEffect(() => {
    loadQuestions();
  }, [loadQuestions]);

  // Handle generate questions
  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    setSuccess(null);
    setGenerateDialogOpen(false);

    try {
      const result = await generatePoolQuestions(selectedLanguage, generateLevel, generateCount);
      
      if (result.success) {
        setSuccess(`Generated ${result.stats?.verified || 0} questions for ${selectedLanguage}/${generateLevel}`);
        // Reload data
        await loadPoolStatus();
        if (generateLevel === selectedLevel) {
          await loadQuestions();
        }
      } else {
        setError(result.error || "Failed to generate questions");
      }
    } catch (err) {
      setError(err.message);
    }
    
    setGenerating(false);
  };

  // Handle toggle question
  const handleToggle = async (questionId) => {
    try {
      const result = await togglePoolQuestion(questionId);
      if (result.success) {
        // Update local state
        setQuestions(questions.map(q => 
          q.id === questionId ? { ...q, isActive: result.isActive } : q
        ));
      } else {
        setError(result.error);
      }
    } catch (err) {
      setError(err.message);
    }
  };

  // Get status color
  const getStatusColor = (count) => {
    if (count >= 10) return "success";
    if (count >= 5) return "warning";
    return "error";
  };

  return (
    <Box>
      {/* Page Title */}
      <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "center", mb: 3 }}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>
          Question Pool Management
        </Typography>
        <Button
          variant="contained"
          onClick={() => setGenerateDialogOpen(true)}
          disabled={generating}
          sx={{ bgcolor: "#9C6B4E", "&:hover": { bgcolor: "#7d5640" } }}
        >
          {generating ? <CircularProgress size={20} color="inherit" /> : "Generate Questions"}
        </Button>
      </Box>

      {/* Alerts */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}
      {success && (
        <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess(null)}>
          {success}
        </Alert>
      )}
      {generating && (
        <Alert severity="info" sx={{ mb: 2 }}>
          <Box sx={{ display: "flex", alignItems: "center", gap: 2 }}>
            <CircularProgress size={20} />
            Generating questions... This may take 1-2 minutes.
          </Box>
        </Alert>
      )}

      {/* Pool Status Overview */}
      <Paper sx={{ p: 3, mb: 3, borderRadius: 2 }}>
        <Typography variant="h6" sx={{ fontWeight: 600, mb: 2 }}>
          Pool Status - Python
        </Typography>
        
        {poolStatus ? (
          <Grid container spacing={2}>
            {LEVELS.map((level) => {
              const status = poolStatus?.python?.[level] || {};
              return (
                <Grid item xs={12} sm={6} md={2.4} key={level}>
                  <Paper
                    sx={{
                      p: 2,
                      textAlign: "center",
                      bgcolor: status.isReady ? "#e8f5e9" : "#fff3e0",
                      border: selectedLevel === level ? "2px solid #9C6B4E" : "1px solid #ddd",
                      cursor: "pointer",
                    }}
                    onClick={() => setSelectedLevel(level)}
                  >
                    <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                      {level}
                    </Typography>
                    <Typography variant="h4" sx={{ fontWeight: 700, my: 1 }}>
                      {status.verifiedCount || 0}
                    </Typography>
                    <Chip
                      size="small"
                      label={status.isReady ? "Ready" : "Needs Questions"}
                      color={getStatusColor(status.verifiedCount)}
                    />
                  </Paper>
                </Grid>
              );
            })}
          </Grid>
        ) : (
          <Box sx={{ display: "flex", justifyContent: "center", py: 3 }}>
            <CircularProgress />
          </Box>
        )}
      </Paper>

      {/* Filters */}
      <Paper sx={{ p: 2, mb: 3, borderRadius: 2 }}>
        <Grid container spacing={2} alignItems="center">
          <Grid item xs={12} sm={4}>
            <FormControl fullWidth size="small">
              <InputLabel>Language</InputLabel>
              <Select
                value={selectedLanguage}
                label="Language"
                onChange={(e) => setSelectedLanguage(e.target.value)}
              >
                {LANGUAGES.map((lang) => (
                  <MenuItem key={lang} value={lang}>
                    {lang.toUpperCase()}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={4}>
            <FormControl fullWidth size="small">
              <InputLabel>Level</InputLabel>
              <Select
                value={selectedLevel}
                label="Level"
                onChange={(e) => setSelectedLevel(e.target.value)}
              >
                {LEVELS.map((level) => (
                  <MenuItem key={level} value={level}>
                    {level}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={4}>
            <Button variant="outlined" onClick={loadQuestions} disabled={loading}>
              Refresh
            </Button>
          </Grid>
        </Grid>
      </Paper>

      {/* Questions Table */}
      <Paper sx={{ borderRadius: 2 }}>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow sx={{ bgcolor: "#f5f5f5" }}>
                <TableCell sx={{ fontWeight: 600 }}>Function Name</TableCell>
                <TableCell sx={{ fontWeight: 600 }}>Question</TableCell>
                <TableCell sx={{ fontWeight: 600 }} align="center">Times Shown</TableCell>
                <TableCell sx={{ fontWeight: 600 }} align="center">Success Rate</TableCell>
                <TableCell sx={{ fontWeight: 600 }} align="center">Difficulty</TableCell>
                <TableCell sx={{ fontWeight: 600 }} align="center">Status</TableCell>
                <TableCell sx={{ fontWeight: 600 }} align="center">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={7}>
                    <LinearProgress />
                  </TableCell>
                </TableRow>
              ) : questions.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} align="center" sx={{ py: 4 }}>
                    <Typography color="text.secondary">
                      No questions in pool for {selectedLanguage}/{selectedLevel}
                    </Typography>
                    <Button
                      variant="contained"
                      sx={{ mt: 2, bgcolor: "#9C6B4E" }}
                      onClick={() => {
                        setGenerateLevel(selectedLevel);
                        setGenerateDialogOpen(true);
                      }}
                    >
                      Generate Questions
                    </Button>
                  </TableCell>
                </TableRow>
              ) : (
                questions.map((q) => (
                  <TableRow key={q.id} sx={{ "&:hover": { bgcolor: "#fafafa" } }}>
                    <TableCell>
                      <Typography sx={{ fontFamily: "monospace", fontWeight: 600 }}>
                        {q.function}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Typography
                        sx={{
                          maxWidth: 300,
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                          whiteSpace: "nowrap",
                        }}
                        title={q.questionText}
                      >
                        {q.questionText}
                      </Typography>
                    </TableCell>
                    <TableCell align="center">{q.metrics?.timesShown || 0}</TableCell>
                    <TableCell align="center">
                      {q.metrics?.successRate ? `${q.metrics.successRate}%` : "N/A"}
                    </TableCell>
                    <TableCell align="center">
                      <Chip
                        size="small"
                        label={
                          q.metrics?.difficultyScore > 60
                            ? "Hard"
                            : q.metrics?.difficultyScore > 40
                            ? "Medium"
                            : "Easy"
                        }
                        color={
                          q.metrics?.difficultyScore > 60
                            ? "error"
                            : q.metrics?.difficultyScore > 40
                            ? "warning"
                            : "success"
                        }
                      />
                    </TableCell>
                    <TableCell align="center">
                      <Chip
                        size="small"
                        label={q.isActive ? "Active" : "Disabled"}
                        color={q.isActive ? "success" : "default"}
                      />
                    </TableCell>
                    <TableCell align="center">
                      <Button
                        size="small"
                        onClick={() => handleToggle(q.id)}
                        color={q.isActive ? "error" : "success"}
                      >
                        {q.isActive ? "Disable" : "Enable"}
                      </Button>
                    </TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>

      {/* Generate Dialog */}
      <Dialog open={generateDialogOpen} onClose={() => setGenerateDialogOpen(false)}>
        <DialogTitle>Generate Questions for Pool</DialogTitle>
        <DialogContent>
          <Box sx={{ pt: 1, display: "flex", flexDirection: "column", gap: 2, minWidth: 300 }}>
            <FormControl fullWidth>
              <InputLabel>Level</InputLabel>
              <Select
                value={generateLevel}
                label="Level"
                onChange={(e) => setGenerateLevel(e.target.value)}
              >
                {LEVELS.map((level) => (
                  <MenuItem key={level} value={level}>
                    {level}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <TextField
              label="Number of Questions"
              type="number"
              value={generateCount}
              onChange={(e) => setGenerateCount(Math.min(50, Math.max(5, parseInt(e.target.value) || 5)))}
              inputProps={{ min: 5, max: 50, step: 5 }}
              helperText="5-50 questions (generated in batches of 5)"
            />
            <Alert severity="info">
              This will use the AI agent to generate {generateCount} verified questions for{" "}
              <strong>{selectedLanguage}/{generateLevel}</strong>. This may take 1-2 minutes.
            </Alert>
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setGenerateDialogOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={handleGenerate}
            sx={{ bgcolor: "#9C6B4E" }}
          >
            Generate
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

