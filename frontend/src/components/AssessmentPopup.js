import React from "react";
import {
  Dialog,
  DialogContent,
  DialogActions,
  Typography,
  Button,
  Box,
} from "@mui/material";

export default function AssessmentPopup({ open, onClose, onStart }) {
  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogContent>
        <Typography variant="h6" fontWeight={700} mb={2}>
          Assessment Instructions
        </Typography>

        <Box sx={{ mb: 2 }}>
          <Typography fontSize={14}>
            ⏱ Duration: <b>45 minutes</b>
          </Typography>
          <Typography fontSize={14}>
            📝 Questions: <b>5</b>
          </Typography>
        </Box>

        <Typography fontSize={14} sx={{ mb: 1 }}>
          • This is a timed assessment. The timer cannot be paused.
        </Typography>
        <Typography fontSize={14} sx={{ mb: 1 }}>
          • Do not refresh or switch tabs during the test.
        </Typography>
        <Typography fontSize={14}>
          • Stable internet connection is recommended.
        </Typography>
      </DialogContent>

      <DialogActions sx={{ px: 3, pb: 2 }}>
        <Button onClick={onClose} variant="outlined">
          Cancel
        </Button>
        <Button onClick={onStart} variant="contained">
          Start Assessment
        </Button>
      </DialogActions>
    </Dialog>
  );
}
