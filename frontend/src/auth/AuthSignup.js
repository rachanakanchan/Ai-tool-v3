import React, { useState } from "react";
import { Box, Paper, Typography, TextField, Button, Checkbox } from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function AuthSignup({ role }) {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
  });

  const handleSignup = () => {
    // later connect backend
    if (role === "admin") {
      navigate("/admin/dashboard");
    } else {
      navigate("/skills");
    }
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        background: "#F5F6FF",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Paper sx={{ p: 4, width: 380, borderRadius: 3 }}>
        <Typography variant="h5" fontWeight={700} textAlign="center">
          Create your account
        </Typography>

        <TextField
          fullWidth
          label="Full Name"
          margin="normal"
          onChange={(e) => setForm({ ...form, name: e.target.value })}
        />

        <TextField
          fullWidth
          label="Email"
          margin="normal"
          onChange={(e) => setForm({ ...form, email: e.target.value })}
        />

        <TextField
          fullWidth
          label="Create Password"
          type="password"
          margin="normal"
          onChange={(e) => setForm({ ...form, password: e.target.value })}
        />

        <Box sx={{ display: "flex", alignItems: "center", mt: 1 }}>
          <Checkbox />
          <Typography>I agree to terms</Typography>
        </Box>

        <Button
          fullWidth
          variant="contained"
          sx={{ mt: 2 }}
          onClick={handleSignup}
        >
          Sign Up
        </Button>

        <Typography textAlign="center" mt={2}>
          Already have an account?{" "}
          <span
            style={{ color: "#5A4BFF", cursor: "pointer" }}
            onClick={() =>
              navigate(role === "admin" ? "/admin-login" : "/login")
            }
          >
            Login
          </span>
        </Typography>
      </Paper>
    </Box>
  );
}
