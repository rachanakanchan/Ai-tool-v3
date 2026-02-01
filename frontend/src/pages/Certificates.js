import React, { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Paper,
  CircularProgress,
  Alert,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import EmojiEventsIcon from "@mui/icons-material/EmojiEvents";

const API_BASE = "http://127.0.0.1:5000/api";

export default function Certificates() {
  const [certificates, setCertificates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchCertificates = async () => {
      try {
        const token = localStorage.getItem("token");
        if (!token) {
          navigate("/login");
          return;
        }

        const response = await fetch(`${API_BASE}/auth/certificates`, {
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
        });

        const data = await response.json();
        
        if (!response.ok) {
          throw new Error(data.error || "Failed to fetch certificates");
        }

        console.log("Certificates response:", data);
        setCertificates(data.certificates || []);
      } catch (err) {
        console.error("Error fetching certificates:", err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    fetchCertificates();
  }, [navigate]);

  if (loading) {
    return (
      <Box
        sx={{
          display: "flex",
          justifyContent: "center",
          alignItems: "center",
          minHeight: "60vh",
        }}
      >
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box sx={{ p: 4, background: "#F5F6FF", minHeight: "100vh" }}>
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 1 }}>
        Certificates
      </Typography>
      <Typography sx={{ color: "#666", mb: 4 }}>
        Your earned certificates based on completed assessments.
      </Typography>

      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}

      {certificates.length === 0 ? (
        <Paper
          sx={{
            p: 4,
            textAlign: "center",
            background: "#FFF9E6",
            border: "1px solid #FFE082",
            borderRadius: 2,
          }}
        >
          <Typography sx={{ color: "#F57C00", fontWeight: 600 }}>
            🎯 No certificates earned yet
          </Typography>
          <Typography sx={{ color: "#666", mt: 1 }}>
            Complete assessments to earn your first certificate!
          </Typography>
        </Paper>
      ) : (
        <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
          {certificates.map((cert) => (
            <Paper
              key={cert.id}
              sx={{
                p: 3,
                display: "flex",
                alignItems: "center",
                gap: 2,
                borderRadius: 2,
                border: "2px solid #4CAF50",
                background: "#fff",
              }}
            >
              <EmojiEventsIcon sx={{ fontSize: 40, color: "#FFD700" }} />
              <Box>
                <Typography sx={{ fontWeight: 700, fontSize: 18, color: "#333" }}>
                  Python Level: {cert.certificate_type}
                </Typography>
                <Typography sx={{ color: "#666", fontSize: 14 }}>
                  Awarded on{" "}
                  {new Date(cert.awarded_at).toLocaleDateString("en-US", {
                    year: "numeric",
                    month: "long",
                    day: "numeric",
                  })}
                </Typography>
              </Box>
            </Paper>
          ))}
        </Box>
      )}
    </Box>
  );
}
