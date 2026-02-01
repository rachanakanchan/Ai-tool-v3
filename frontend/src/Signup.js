import React, { useState } from "react";
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  Checkbox,
  FormControlLabel,
  Alert,
  CircularProgress,
} from "@mui/material";
import { useNavigate } from "react-router-dom";
import { signup, setAuthData } from "./services/api";

export default function Signup() {
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    agree: false,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    const { name, value, checked, type } = e.target;
    setForm({
      ...form,
      [name]: type === "checkbox" ? checked : value,
    });
  };

  const handleSignup = async () => {
    setError("");

    if (!form.name || !form.email || !form.password) {
      setError("Please fill all fields");
      return;
    }

    if (form.password.length < 6) {
      setError("Password must be at least 6 characters");
      return;
    }

    if (!form.agree) {
      setError("Please accept Terms & Privacy Policy");
      return;
    }

    setLoading(true);

    try {
      const result = await signup(form.name, form.email, form.password);

      if (result.success) {
        // Auto login after signup
        if (result.token && result.user) {
          setAuthData(result.token, result.user);
          navigate("/skills");
        } else {
          navigate("/login");
        }
      } else {
        setError(result.error || "Signup failed");
      }
    } catch (e) {
      setError("An error occurred. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        background:
          "radial-gradient(1400px 700px at 90% -10%, #F7F9FF 0%, #EEF2FF 40%, #F8FAFC 100%)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        px: 2,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          width: 460,
          p: 4,
          borderRadius: 3,
          border: "1px solid #e5e7eb",
          boxShadow: "0 12px 40px rgba(15, 23, 42, 0.06)",
          background: "#ffffff",
        }}
      >
        <Typography variant="h5" fontWeight={800} textAlign="center" sx={{ mb: 1 }}>
          Create Your Account
        </Typography>

        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <TextField
          fullWidth
          label="Full Name"
          name="name"
          size="medium"
          value={form.name}
          onChange={handleChange}
          disabled={loading}
          sx={{
            mb: 2,
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <TextField
          fullWidth
          label="Email"
          name="email"
          type="email"
          size="medium"
          value={form.email}
          onChange={handleChange}
          disabled={loading}
          sx={{
            mb: 2,
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <TextField
          fullWidth
          label="Create Password"
          type="password"
          name="password"
          size="medium"
          value={form.password}
          onChange={handleChange}
          disabled={loading}
          helperText="At least 6 characters"
          sx={{
            mb: 2,
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <FormControlLabel
          control={
            <Checkbox
              checked={form.agree}
              onChange={handleChange}
              name="agree"
              disabled={loading}
            />
          }
          label="I agree to Terms of Service and Privacy Policy"
          sx={{ mb: 2, color: "#64748b" }}
        />

        <Button
          fullWidth
          variant="contained"
          size="large"
          disabled={loading}
          sx={{
            py: 1.2,
            textTransform: "none",
            fontWeight: 700,
            background: "#4F46E5",
            ":hover": { background: "#4338CA" },
          }}
          onClick={handleSignup}
        >
          {loading ? <CircularProgress size={24} color="inherit" /> : "Sign Up"}
        </Button>

        <Typography textAlign="center" mt={3} fontSize={14} sx={{ color: "#6b7280" }}>
          Already have an account?{" "}
          <Typography
            component="span"
            sx={{ color: "#4F46E5", cursor: "pointer", fontWeight: 700 }}
            onClick={() => navigate("/login")}
          >
            Login
          </Typography>
        </Typography>
      </Paper>
    </Box>
  );
}
