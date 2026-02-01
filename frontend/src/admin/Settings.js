import React, { useState, useEffect } from "react";
import {
  Box,
  Typography,
  Paper,
  Switch,
  FormControlLabel,
  Divider,
  Button,
  TextField,
  Alert,
  Grid,
} from "@mui/material";

const DEFAULT_SETTINGS = {
  enableAiEvaluation: true,
  allowMultipleAttempts: true,
  showDetailedFeedback: false,
  questionsPerAssessment: 5,
  passingScore: 60,
};

// Level-specific durations (read-only, defined in code)
const LEVEL_DURATIONS = {
  "Beginner": 30,
  "Intermediate1": 45,
  "Intermediate2": 60,
  "Specialist1": 75,
  "Specialist2": 90,
};

export default function Settings() {
  const [settings, setSettings] = useState(DEFAULT_SETTINGS);
  const [saved, setSaved] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  // Load settings from localStorage on mount
  useEffect(() => {
    const storedSettings = localStorage.getItem("adminSettings");
    if (storedSettings) {
      try {
        setSettings({ ...DEFAULT_SETTINGS, ...JSON.parse(storedSettings) });
      } catch (e) {
        console.error("Failed to parse settings:", e);
      }
    }
  }, []);

  const handleChange = (key, value) => {
    setSettings(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
    setSaved(false);
  };

  const handleSave = () => {
    localStorage.setItem("adminSettings", JSON.stringify(settings));
    setSaved(true);
    setHasChanges(false);
    setTimeout(() => setSaved(false), 3000);
  };

  const handleReset = () => {
    if (window.confirm("Reset all settings to defaults?")) {
      setSettings(DEFAULT_SETTINGS);
      localStorage.removeItem("adminSettings");
      setHasChanges(false);
    }
  };

  return (
    <Box>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Settings
      </Typography>

      {saved && (
        <Alert severity="success" sx={{ mb: 2 }}>
          Settings saved successfully!
        </Alert>
      )}

      {/* ASSESSMENT SETTINGS */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Assessment Settings
        </Typography>

        <Grid container spacing={3}>
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              label="Questions per Assessment"
              type="number"
              value={settings.questionsPerAssessment}
              onChange={(e) => handleChange("questionsPerAssessment", parseInt(e.target.value) || 5)}
              inputProps={{ min: 1, max: 20 }}
              helperText="Number of questions in each assessment"
            />
          </Grid>
          <Grid item xs={12} sm={6}>
            <TextField
              fullWidth
              label="Passing Score (%)"
              type="number"
              value={settings.passingScore}
              onChange={(e) => handleChange("passingScore", parseInt(e.target.value) || 60)}
              inputProps={{ min: 0, max: 100 }}
              helperText="Minimum score to pass an assessment"
            />
          </Grid>
        </Grid>
        
        {/* Level-based durations (read-only) */}
        <Typography variant="subtitle2" sx={{ mt: 3, mb: 1, fontWeight: 600 }}>
          Assessment Duration by Level
        </Typography>
        <Grid container spacing={1}>
          {Object.entries(LEVEL_DURATIONS).map(([lvl, mins]) => (
            <Grid item xs={6} sm={2.4} key={lvl}>
              <Paper sx={{ p: 1.5, textAlign: "center", background: "#F9FAFB" }}>
                <Typography variant="h6" sx={{ fontWeight: 700, color: "#4F46E5" }}>
                  {mins} min
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {lvl}
                </Typography>
              </Paper>
            </Grid>
          ))}
        </Grid>
        <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 1 }}>
          Duration increases with level complexity. Modify in code if needed.
        </Typography>
      </Paper>

      {/* AI SETTINGS */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          AI & Evaluation
        </Typography>

        <FormControlLabel
          control={
            <Switch
              checked={settings.enableAiEvaluation}
              onChange={(e) => handleChange("enableAiEvaluation", e.target.checked)}
            />
          }
          label="Enable AI-powered code evaluation"
        />
        <Typography variant="body2" color="text.secondary" sx={{ ml: 6, mb: 2 }}>
          Use AI to evaluate code submissions and provide detailed feedback
        </Typography>

        <FormControlLabel
          control={
            <Switch
              checked={settings.showDetailedFeedback}
              onChange={(e) => handleChange("showDetailedFeedback", e.target.checked)}
            />
          }
          label="Show detailed feedback to candidates"
        />
        <Typography variant="body2" color="text.secondary" sx={{ ml: 6 }}>
          Display AI-generated feedback about code quality and improvements
        </Typography>
      </Paper>

      {/* PROGRESSION SETTINGS */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          Progression Rules
        </Typography>

        <FormControlLabel
          control={
            <Switch
              checked={settings.allowMultipleAttempts}
              onChange={(e) => handleChange("allowMultipleAttempts", e.target.checked)}
            />
          }
          label="Allow multiple attempts"
        />
        <Typography variant="body2" color="text.secondary" sx={{ ml: 6 }}>
          Allow candidates to retry failed assessments
        </Typography>
      </Paper>

      {/* SYSTEM INFO */}
      <Paper sx={{ p: 3, mb: 3, background: "#F9FAFB" }}>
        <Typography variant="h6" sx={{ mb: 2 }}>
          System Information
        </Typography>

        <Grid container spacing={2}>
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">Version</Typography>
            <Typography variant="body1" sx={{ fontWeight: 600 }}>Ai-tool v3.0.0</Typography>
          </Grid>
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">Backend</Typography>
            <Typography variant="body1" sx={{ fontWeight: 600 }}>http://127.0.0.1:5000</Typography>
          </Grid>
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">Question System</Typography>
            <Typography variant="body1" sx={{ fontWeight: 600 }}>Pool-based (v3)</Typography>
          </Grid>
          <Grid item xs={12} sm={6}>
            <Typography variant="body2" color="text.secondary">AI Model</Typography>
            <Typography variant="body1" sx={{ fontWeight: 600 }}>GPT (LangGraph Agent)</Typography>
          </Grid>
        </Grid>
      </Paper>

      {/* ACTIONS */}
      <Divider sx={{ my: 3 }} />

      <Box sx={{ display: "flex", gap: 2 }}>
        <Button
          variant="contained"
          color="primary"
          onClick={handleSave}
          disabled={!hasChanges}
        >
          Save Settings
        </Button>
        <Button
          variant="outlined"
          color="error"
          onClick={handleReset}
        >
          Reset to Defaults
        </Button>
      </Box>

      <Typography variant="caption" color="text.secondary" sx={{ display: "block", mt: 2 }}>
        Note: Some settings require backend configuration and are stored locally for UI purposes.
      </Typography>
    </Box>
  );
}
