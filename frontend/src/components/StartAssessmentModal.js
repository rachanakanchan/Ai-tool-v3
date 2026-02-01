import React from "react";
import {
  Dialog,
  DialogContent,
  Typography,
  Box,
  Button,
} from "@mui/material";

export default function StartAssessmentModal({ open, onClose, onStart }) {
  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogContent sx={{ p: 4 }}>
        <Typography variant="h5" fontWeight={700} mb={2}>
          Assessment Instructions
        </Typography>

        <Box sx={{ display: "flex", gap: 3, mb: 3 }}>
          <Typography>⏱ Duration: <b>45 minutes</b></Typography>
          <Typography>📝 Questions: <b>5</b></Typography>
        </Box>

        <Typography sx={{ fontSize: 14, mb: 1 }}>
          • This is a timed assessment. The timer cannot be paused.
        </Typography>
        <Typography sx={{ fontSize: 14, mb: 1 }}>
          • Do not refresh or switch tabs during the test.
        </Typography>
        <Typography sx={{ fontSize: 14, mb: 3 }}>
          • Stable internet connection is recommended.
        </Typography>

        <Box sx={{ display: "flex", justifyContent: "space-between", mt: 3 }}>
          <Button variant="outlined" onClick={onClose}>
            Cancel
          </Button>
          <Button variant="contained" onClick={onStart}>
            Start Assessment
          </Button>
        </Box>
      </DialogContent>
    </Dialog>
  );
}
