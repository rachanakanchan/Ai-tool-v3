import React, { useState } from "react";
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  Checkbox,
  FormControlLabel,
  Link,
  Alert,
  CircularProgress,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import { adminLogin } from "../services/adminApi";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleAdminLogin = async () => {
    if (!email || !password) {
      setError("Please enter email and password");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await adminLogin(email, password);

      if (result.success) {
        navigate("/admin/dashboard");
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
      handleAdminLogin();
    }
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        background:
          "radial-gradient(1200px 600px at 10% 0%, #F7F9FF 0%, #EEF2FF 40%, #F8FAFC 100%)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        px: 2,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          p: 5,
          width: 520,
          borderRadius: 3,
          border: "1px solid #e5e7eb",
          boxShadow: "0 12px 40px rgba(15, 23, 42, 0.06)",
          background: "#ffffff",
        }}
      >
        {/* Logo */}
        <Typography
          variant="h6"
          sx={{ fontWeight: 800, color: "#4F46E5", mb: 2 }}
        >
          SkillForge
        </Typography>

        <Typography variant="h4" fontWeight={900} sx={{ mb: 0.5 }}>
          Admin Portal
        </Typography>
        <Typography sx={{ color: "#6b7280", mb: 3 }}>
          Login to manage assessments
        </Typography>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <TextField
          fullWidth
          label="Admin Email"
          margin="normal"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={loading}
          sx={{
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <TextField
          fullWidth
          label="Password"
          type="password"
          margin="normal"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          onKeyPress={handleKeyPress}
          disabled={loading}
          sx={{
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            mt: 1,
          }}
        >
          <FormControlLabel
            control={
              <Checkbox
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
              />
            }
            label="Remember me"
            sx={{ color: "#64748b" }}
          />
          <Link
            component="button"
            onClick={() =>
              alert("Forgot password: Please contact the system administrator.")
            }
            sx={{ fontWeight: 600 }}
          >
            Forgot password
          </Link>
        </Box>

        <Button
          fullWidth
          variant="contained"
          disabled={loading}
          sx={{
            mt: 3,
            py: 1.3,
            fontSize: 16,
            fontWeight: 700,
            background: "#4F46E5",
            ":hover": { background: "#4338CA" },
          }}
          onClick={handleAdminLogin}
        >
          {loading ? <CircularProgress size={24} color="inherit" /> : "Login"}
        </Button>

        <Typography sx={{ mt: 3, textAlign: "center", color: "#6b7280" }}>
          Default: admin@skillforge.com / admin123
        </Typography>

        <Typography sx={{ mt: 2, textAlign: "center" }}>
          Don&apos;t have an account?{" "}
          <Link
            component="button"
            onClick={() => navigate("/admin-signup")}
            sx={{ fontWeight: 700 }}
          >
            Sign up
          </Link>
        </Typography>
      </Paper>
    </Box>
  );
}
