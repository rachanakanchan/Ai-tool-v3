import React, { useEffect } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import { Box } from "@mui/material";
import NavBar from "../components/NavBar";
import { isAuthenticated, getStoredUser } from "../services/api";

/**
 * Layout wrapper for candidate pages.
 * Handles authentication check and redirects unauthenticated users.
 */
export default function CandidateLayout() {
  const navigate = useNavigate();

  useEffect(() => {
    // Check authentication
    if (!isAuthenticated()) {
      navigate("/login");
      return;
    }

    // Check if user is a candidate (not admin)
    const user = getStoredUser();
    if (user?.role === "admin") {
      navigate("/admin/dashboard");
      return;
    }
  }, [navigate]);

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#f8fafc" }}>
      <NavBar />
      <Box sx={{ pt: 8 }}>
        <Outlet />
      </Box>
    </Box>
  );
}
