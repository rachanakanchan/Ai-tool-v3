import React, { useState } from "react";
import {
  Box,
  Paper,
  TextField,
  Typography,
  Button,
  Checkbox,
  FormControlLabel,
  Alert,
  CircularProgress,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import { login } from "./services/api";

export default function Login() {
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async () => {
    if (!email || !password) {
      setError("Please enter email and password");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await login(email, password);
      
      if (result.success) {
        navigate("/skills");
      } else {
        setError(result.error || "Login failed");
      }
    } catch (e) {
      setError("An error occurred. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter") {
      handleLogin();
    }
  };

  return (
    <Box
      sx={{
        position: "relative",
        minHeight: "100vh",
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        px: 2,
        backgroundImage: "url(/assets/auth-bg.jpg)",
        backgroundSize: "cover",
        backgroundPosition: "center",
        backgroundRepeat: "no-repeat",
      }}
    >
      {/* Top-left brand logo */}
      <Box sx={{ position: "absolute", top: 24, left: 24 }}>
        <Typography
          variant="h5"
          sx={{ fontWeight: 800, color: "#4F46E5" }}
        >
          SkillForge
        </Typography>
      </Box>
      
      <Paper
        elevation={0}
        sx={{
          width: 520,
          p: 5,
          borderRadius: 3,
          backdropFilter: "blur(6px)",
          background: "rgba(255,255,255,0.9)",
          boxShadow: "0 20px 50px rgba(0,0,0,0.25)",
        }}
      >
        <Typography
          variant="h4"
          sx={{ fontWeight: 900, textAlign: "center", letterSpacing: 0.2, mb: 3 }}
        >
          Welcome !
        </Typography>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <TextField
          fullWidth
          label="Email"
          size="medium"
          sx={{
            mb: 2,
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={loading}
        />

        <TextField
          fullWidth
          label="Password"
          type="password"
          size="medium"
          sx={{
            mb: 1,
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={loading}
        />

        <FormControlLabel
          control={<Checkbox />}
          label="Remember me"
          sx={{ color: "#64748b", mt: 0.5 }}
        />

        <Button
          fullWidth
          variant="contained"
          sx={{
            mt: 2.5,
            py: 1.4,
            textTransform: "none",
            fontWeight: 700,
            letterSpacing: 0.2,
            background: "#4F46E5",
            ":hover": { background: "#4338CA" },
          }}
          onClick={handleLogin}
          disabled={loading}
        >
          {loading ? <CircularProgress size={24} color="inherit" /> : "Login"}
        </Button>

        <Typography sx={{ textAlign: "center", mt: 3, color: "#111827" }}>
          Don&apos;t have an account?{" "}
          <Typography
            component="span"
            sx={{
              color: "#8b5cf6",
              cursor: "pointer",
              fontWeight: 700,
              ml: 0.5,
            }}
            onClick={() => navigate("/signup")}
          >
            Sign up
          </Typography>
        </Typography>
      </Paper>
    </Box>
  );
}
