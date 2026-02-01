import React from "react";
import { Box, Paper, Typography, Button } from "@mui/material";
import { useNavigate } from "react-router-dom";
import { getUserProgress } from "../utils/userProgress";

export default function CertificateScreen() {
  const navigate = useNavigate();

  const user = JSON.parse(localStorage.getItem("user")) || {};
  const progress = getUserProgress();

  // 🚫 Safety check
  if (!progress.graduated) {
    navigate("/certificate");
    return null;
  }

  const username = user.name || "Candidate";

  return (
    <Box sx={{ p: 4 }}>
      <Paper sx={{ p: 4, maxWidth: 650, mx: "auto" }}>
        {/* Header */}
        <Typography
          variant="h5"
          sx={{ textAlign: "center", mb: 3, color: "green", fontWeight: 700 }}
        >
          ✔ Course Completed
        </Typography>

        <Typography sx={{ textAlign: "center", mb: 3 }}>
          You have successfully completed the Python Assessment
        </Typography>

        {/* Certificate */}
        <Paper sx={{ p: 3, mt: 2 }}>
          <Typography variant="h6" sx={{ fontWeight: 700 }}>
            🎓 Certificate Preview
          </Typography>

          <Box
            sx={{
              mt: 2,
              p: 3,
              border: "2px solid black",
              textAlign: "center",
            }}
          >
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              CERTIFICATE OF ACHIEVEMENT
            </Typography>

            <Typography sx={{ mt: 2 }}>This certifies that</Typography>

            <Typography
              variant="h6"
              sx={{ mt: 1, fontWeight: 700, fontSize: "22px" }}
            >
              {username}
            </Typography>

            <Typography sx={{ mt: 2 }}>
              has successfully completed the
            </Typography>

            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              Python Skill Assessment
            </Typography>

            <Typography sx={{ mt: 3 }}>
              Issued on: {new Date().toLocaleDateString()}
            </Typography>
          </Box>

          {/* Actions */}
          <Box sx={{ mt: 3, textAlign: "center" }}>
            <Button variant="contained" sx={{ mr: 2 }}>
              Download PDF
            </Button>
            <Button variant="outlined" sx={{ mr: 2 }}>
              Share on LinkedIn
            </Button>
            <Button variant="outlined">
              Copy Verification Link
            </Button>
          </Box>
        </Paper>

        <Box sx={{ textAlign: "center", mt: 3 }}>
          <Button variant="contained" onClick={() => navigate("/skills")}>
            Back to Skills →
          </Button>
        </Box>
      </Paper>
    </Box>
  );
}
