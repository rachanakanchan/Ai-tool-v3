import React from "react";
import { Box, Typography, Paper, Button, Grid, Divider } from "@mui/material";

export default function AdminReports() {
  return (
    <Box>
      {/* PAGE TITLE */}
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Reports & Analytics
      </Typography>

      <Paper sx={{ p: 4, borderRadius: 3 }}>
        <Grid container spacing={4}>

          {/* ================= LEFT : PERFORMANCE ================= */}
          <Grid item xs={12} md={6}>
            <Typography fontWeight={600} mb={2}>
              User Performance Metrics
            </Typography>

            <Box sx={{ lineHeight: 1.9 }}>
              <Typography>Python – Average Score by Level</Typography>
              <Divider sx={{ my: 1 }} />

              <Typography>Beginner: <b>72%</b></Typography>
              <Typography>Intermediate 1: <b>65%</b></Typography>
              <Typography>Intermediate 2: <b>58%</b></Typography>
              <Typography>Specialist 1: <b>54%</b></Typography>
              <Typography>Specialist 2: <b>49%</b></Typography>
            </Box>
          </Grid>

          {/* ================= RIGHT : INSIGHTS ================= */}
          <Grid item xs={12} md={6}>
            <Typography fontWeight={600} mb={2}>
              Completion Insights
            </Typography>

            <Box sx={{ lineHeight: 1.9 }}>
              <Typography>
                Avg Completion Time: <b>18 mins</b>
              </Typography>
              <Typography>
                Most Attempted Skill: <b>Python</b>
              </Typography>
              <Typography>
                Highest Failure Level: <b>Intermediate 2</b>
              </Typography>
              <Typography>
                AI Evaluation Accuracy: <b>94%</b>
              </Typography>
            </Box>

            {/* ACTIONS */}
            <Box sx={{ mt: 3 }}>
              <Button variant="contained" sx={{ mr: 2 }}>
                Export PDF
              </Button>
              <Button variant="outlined">
                Export CSV
              </Button>
            </Box>
          </Grid>

        </Grid>
      </Paper>
    </Box>
  );
}
