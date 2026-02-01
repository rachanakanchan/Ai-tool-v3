import React, { useState } from "react";
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  Link,
  Checkbox,
  FormControlLabel
} from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function AdminSignup() {
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [agree, setAgree] = useState(false);

  const handleSignup = () => {
    if (!name || !email || !password) {
      alert("Please fill all fields");
      return;
    }

    if (!agree) {
      alert("Please accept the Terms of Service and Privacy Policy");
      return;
    }

    // Save admin credentials (TEMP – frontend only)
    const admin = { name, email, password };
    localStorage.setItem("adminCredentials", JSON.stringify(admin));

    alert("Admin account created successfully!");
    navigate("/admin-login");
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background:
          "radial-gradient(1400px 700px at 90% -10%, #F7F9FF 0%, #EEF2FF 40%, #F8FAFC 100%)",
        px: 2,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          p: 5,
          width: 520,
          borderRadius: 3,
          textAlign: "center",
          border: "1px solid #e5e7eb",
          boxShadow: "0 12px 40px rgba(15, 23, 42, 0.06)",
          background: "#fff",
        }}
      >
        {/* Logo */}
        <Typography
          variant="h6"
          sx={{ fontWeight: 800, color: "#4F46E5", mb: 2 }}
        >
          SkillForge
        </Typography>

        <Typography variant="h5" sx={{ fontWeight: 800, mb: 1, textAlign: "left" }}>
          Create admin account
        </Typography>

        <TextField
          fullWidth
          label="Full Name"
          margin="normal"
          value={name}
          onChange={(e) => setName(e.target.value)}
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
          label="Email"
          margin="normal"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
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
          sx={{
            "& .MuiOutlinedInput-root": {
              "& fieldset": { borderColor: "#e5e7eb" },
              "&:hover fieldset": { borderColor: "#c7d2fe" },
              "&.Mui-focused fieldset": { borderColor: "#818cf8" },
            },
          }}
        />

        <FormControlLabel
          control={
            <Checkbox checked={agree} onChange={(e) => setAgree(e.target.checked)} />
          }
          label="I agree to Terms of Service and Privacy Policy"
          sx={{ mt: 1, color: "#64748b" }}
        />

        <Button
          fullWidth
          variant="contained"
          sx={{
            mt: 3,
            py: 1.3,
            background: "#4F46E5",
            fontWeight: 700,
            ":hover": { background: "#4338CA" },
          }}
          onClick={handleSignup}
          disabled={!agree}
        >
          Sign Up
        </Button>

        <Typography sx={{ mt: 3 }}>
          Already have an account?{" "}
          <Link
            component="button"
            onClick={() => navigate("/admin-login")}
            sx={{ fontWeight: 700, color: "#4F46E5" }}
          >
            Login
          </Link>
        </Typography>
      </Paper>
    </Box>
  );
}
