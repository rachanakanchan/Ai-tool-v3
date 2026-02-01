import React, { useState, useEffect } from "react";
import {
  Box,
  Paper,
  Typography,
  Switch,
  FormControlLabel,
  Button,
  Divider,
} from "@mui/material";

export default function Settings() {
  const [darkMode, setDarkMode] = useState(
    localStorage.getItem("darkMode") === "true"
  );

  const user = JSON.parse(localStorage.getItem("user")) || {};

  useEffect(() => {
    localStorage.setItem("darkMode", darkMode);
  }, [darkMode]);

  const resetProgress = () => {
    const confirm = window.confirm(
      "Are you sure you want to reset your assessment progress?"
    );
    if (!confirm) return;

    localStorage.setItem(
      "ai_assessment_progress",
      JSON.stringify({
        currentLevel: "Beginner",
        attempts: {},
        graduated: false,
      })
    );

    alert("Assessment progress reset successfully.");
  };

  return (
    <Box sx={{ p: 4 }}>
      <Paper sx={{ p: 3, borderRadius: 3, maxWidth: 600 }}>
        <Typography variant="h5" sx={{ fontWeight: 600 }}>
          Settings
        </Typography>

        <Typography sx={{ mt: 1, color: "gray", fontSize: 14 }}>
          Manage your preferences and account settings
        </Typography>

        <Divider sx={{ my: 3 }} />

        {/* Account Info */}
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          Account
        </Typography>

        <Typography sx={{ mt: 1 }}>👤 {user.name}</Typography>
        <Typography sx={{ color: "gray" }}>📧 {user.email}</Typography>

        <Divider sx={{ my: 3 }} />

        {/* Preferences */}
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          Preferences
        </Typography>

        <FormControlLabel
          control={
            <Switch
              checked={darkMode}
              onChange={(e) => setDarkMode(e.target.checked)}
            />
          }
          label="Dark Mode"
          sx={{ mt: 1 }}
        />

        <Divider sx={{ my: 3 }} />

        {/* Danger Zone */}
        <Typography variant="h6" sx={{ fontWeight: 600, color: "error.main" }}>
          Danger Zone
        </Typography>

        <Typography sx={{ mt: 1, color: "gray", fontSize: 14 }}>
          Resetting progress will remove all your completed levels.
        </Typography>

        <Button
          variant="contained"
          color="error"
          sx={{ mt: 2 }}
          onClick={resetProgress}
        >
          Reset Assessment Progress
        </Button>
      </Paper>
    </Box>
  );
}
