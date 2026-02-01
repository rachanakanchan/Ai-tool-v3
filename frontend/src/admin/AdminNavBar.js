import { AppBar, Toolbar, Typography, Box, Button } from "@mui/material";
import { useNavigate } from "react-router-dom";

export default function AdminNavBar() {
  const navigate = useNavigate();

  return (
    <AppBar position="static" sx={{ background: "#F7F4EF", color: "#333" }}>
      <Toolbar sx={{ display: "flex", justifyContent: "space-between" }}>
        
        {/* Logo */}
        <Typography
          fontWeight={700}
          sx={{ cursor: "pointer", color: "#4F46E5" }}
          onClick={() => navigate("/admin/dashboard")}
        >
          SkillForge
        </Typography>

        {/* Tabs */}
        <Box sx={{ display: "flex", gap: 3 }}>
          <Button onClick={() => navigate("/admin/dashboard")}>Dashboard</Button>
          <Button onClick={() => navigate("/admin/question-pool")}>Question Pool</Button>
          <Button onClick={() => navigate("/admin/candidates")}>Users</Button>
          <Button onClick={() => navigate("/admin/results")}>Reports</Button>
          <Button onClick={() => navigate("/admin/settings")}>Settings</Button>
          <Button
            color="error"
            onClick={() => {
              localStorage.removeItem("token");
              localStorage.removeItem("user");
              localStorage.removeItem("admin");
              localStorage.removeItem("adminUser");
              navigate("/admin-login");
            }}
          >
            Logout
          </Button>
        </Box>
      </Toolbar>
    </AppBar>
  );
}
