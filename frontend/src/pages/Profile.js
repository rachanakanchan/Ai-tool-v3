import React, { useState } from "react";
import {
  Box,
  Paper,
  Typography,
  Avatar,
  Button,
  Modal,
  TextField,
} from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function Profile() {
  const navigate = useNavigate();

  const storedUser = JSON.parse(localStorage.getItem("user")) || {};
  const emailLocal = (storedUser.email || "").split("@")[0] || "user";
  const capitalize = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);

  const [open, setOpen] = useState(false);
  const [name, setName] = useState(storedUser.name || capitalize(emailLocal));
  const [profilePic, setProfilePic] = useState(
    storedUser.profilePic || ""
  );

  const handleImageUpload = (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = () => {
      setProfilePic(reader.result);
    };
    reader.readAsDataURL(file);
  };

  const handleSave = () => {
    const updatedUser = {
      ...storedUser,
      name,
      profilePic,
    };

    localStorage.setItem("user", JSON.stringify(updatedUser));
    setOpen(false);
  };

  const logout = () => {
    // ❗ Only remove user session, NOT progress
    localStorage.removeItem("user");
    navigate("/login");
  };

  return (
    <Box sx={{ p: 4 }}>
      {/* Profile Card */}
      <Paper
        elevation={2}
        sx={{
          p: 3,
          display: "flex",
          alignItems: "center",
          gap: 3,
          borderRadius: 3,
        }}
      >
        <Avatar src={profilePic} sx={{ width: 80, height: 80 }} />

        <Box sx={{ flex: 1 }}>
          <Typography variant="h5" sx={{ fontWeight: 600 }}>
            {name}
          </Typography>
        </Box>

        <Button variant="outlined" onClick={() => setOpen(true)}>
          Edit
        </Button>
      </Paper>

      {/* Info */}
      <Paper sx={{ mt: 4, p: 3, borderRadius: 3 }}>
        <Typography variant="h6" sx={{ fontWeight: 600 }}>
          Personal Information
        </Typography>

        <Typography sx={{ mt: 2 }}>
          📧 {storedUser.email}
        </Typography>

        <Button
          variant="contained"
          color="error"
          sx={{ mt: 3 }}
          onClick={logout}
        >
          Logout
        </Button>
      </Paper>

      {/* Edit Modal */}
      <Modal open={open} onClose={() => setOpen(false)}>
        <Paper sx={{ p: 3, mt: "10%", mx: "auto", width: 400 }}>
          <Typography variant="h6">Edit Profile</Typography>

          <TextField
            label="Full Name"
            fullWidth
            sx={{ mt: 2 }}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />

          <Typography sx={{ mt: 2 }}>Profile Picture</Typography>
          <input type="file" accept="image/*" onChange={handleImageUpload} />

          <Button
            fullWidth
            sx={{ mt: 2 }}
            variant="contained"
            onClick={handleSave}
          >
            Save
          </Button>
        </Paper>
      </Modal>
    </Box>
  );
}
