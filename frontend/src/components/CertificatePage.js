import React from "react";
import { Box, Typography, Button, Paper } from "@mui/material";
import { useNavigate } from "react-router-dom";
import CertificateScreen from "../components/CertificateScreen";
import { getUserProgress } from "../utils/userProgress";

export default function CertificatePage() {
  const navigate = useNavigate();

  const progress = getUserProgress();

  const isGraduated = progress.graduated === true;

  if (isGraduated) {
    return <CertificateScreen />;
  }

  return (
    <Box
      sx={{
        minHeight: "calc(100vh - 64px)",
        background: "#f6f8fb",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        px: 2,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          width: 480,
          p: 4,
          borderRadius: 2,
          border: "1px solid #e5e7eb",
          boxShadow: "0 8px 24px rgba(0,0,0,0.06)",
          textAlign: "center",
        }}
      >
        <Typography sx={{ fontSize: 42, mb: 1 }}>🔒</Typography>

        <Typography variant="h6" sx={{ fontWeight: 600, mb: 1 }}>
          Certificate Locked
        </Typography>

        <Typography
          sx={{
            color: "#6b7280",
            fontSize: 14,
            mb: 3,
          }}
        >
          You must successfully clear <b>all levels</b> to unlock your
          certificate.
        </Typography>

        <Button
          variant="contained"
          fullWidth
          sx={{
            textTransform: "none",
            fontWeight: 600,
            py: 1.2,
            background: "#2563eb",
            ":hover": { background: "#1d4ed8" },
          }}
          onClick={() => navigate("/skills")}
        >
          Go to Skills
        </Button>
      </Paper>
    </Box>
  );
}
