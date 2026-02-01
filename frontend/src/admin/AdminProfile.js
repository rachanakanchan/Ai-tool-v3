import React, { useEffect, useState } from "react";
import {
  Box,
  Typography,
  Card,
  CardContent,
  Avatar,
  Divider,
  Button,
  TextField,
  CircularProgress,
  Alert,
} from "@mui/material";

export default function AdminProfile() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState("");
  const [saveStatus, setSaveStatus] = useState("");

  useEffect(() => {
    // Load user from localStorage
    const storedUser = localStorage.getItem("user");
    if (storedUser) {
      try {
        const parsed = JSON.parse(storedUser);
        setUser(parsed);
        setEditName(parsed.name || "");
      } catch (e) {
        console.error("Failed to parse user:", e);
      }
    }
    setLoading(false);
  }, []);

  const handleSave = () => {
    if (!editName.trim()) {
      setSaveStatus("error");
      return;
    }
    
    const updatedUser = { ...user, name: editName };
    localStorage.setItem("user", JSON.stringify(updatedUser));
    setUser(updatedUser);
    setEditing(false);
    setSaveStatus("success");
    setTimeout(() => setSaveStatus(""), 3000);
  };

  if (loading) {
    return (
      <Box sx={{ display: "flex", justifyContent: "center", py: 10 }}>
        <CircularProgress />
      </Box>
    );
  }

  const displayUser = user || {
    name: "Admin",
    email: "admin@skillforge.com",
    role: "admin",
  };

  return (
    <Box>
      {/* PAGE TITLE */}
      <Typography variant="h5" sx={{ fontWeight: 700, mb: 3 }}>
        Admin Profile
      </Typography>

      {saveStatus === "success" && (
        <Alert severity="success" sx={{ mb: 2, maxWidth: 520 }}>
          Profile updated successfully!
        </Alert>
      )}

      <Card
        sx={{
          maxWidth: 520,
          borderRadius: 3,
          boxShadow: "0 6px 18px rgba(0,0,0,0.06)",
        }}
      >
        <CardContent>
          {/* ADMIN HEADER */}
          <Box display="flex" alignItems="center" mb={3}>
            <Avatar
              sx={{
                width: 64,
                height: 64,
                mr: 2,
                bgcolor: "#4F46E5",
                fontWeight: 700,
                fontSize: 24,
              }}
            >
              {displayUser.name?.charAt(0)?.toUpperCase() || "A"}
            </Avatar>

            <Box sx={{ flex: 1 }}>
              {editing ? (
                <TextField
                  fullWidth
                  size="small"
                  label="Name"
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  sx={{ mb: 1 }}
                />
              ) : (
                <Typography fontWeight={600}>{displayUser.name}</Typography>
              )}
              <Typography variant="body2" color="text.secondary">
                {displayUser.role === "admin" ? "Administrator" : displayUser.role}
              </Typography>
            </Box>
          </Box>

          <Divider sx={{ mb: 2 }} />

          {/* ADMIN DETAILS */}
          <Typography variant="body2" mb={1}>
            <strong>Email:</strong> {displayUser.email}
          </Typography>

          <Typography variant="body2" mb={1}>
            <strong>Role:</strong> {displayUser.role === "admin" ? "Administrator" : displayUser.role}
          </Typography>

          <Typography variant="body2" mb={2}>
            <strong>User ID:</strong> {displayUser.id || "N/A"}
          </Typography>

          {/* ACTIONS */}
          <Box sx={{ display: "flex", gap: 1 }}>
            {editing ? (
              <>
                <Button variant="contained" size="small" onClick={handleSave}>
                  Save
                </Button>
                <Button variant="outlined" size="small" onClick={() => setEditing(false)}>
                  Cancel
                </Button>
              </>
            ) : (
              <Button variant="outlined" size="small" onClick={() => setEditing(true)}>
                Edit Profile
              </Button>
            )}
          </Box>
        </CardContent>
      </Card>
    </Box>
  );
}
