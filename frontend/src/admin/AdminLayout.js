import React, { useEffect } from "react";
import { Outlet, useNavigate } from "react-router-dom";
import { Box } from "@mui/material";
import AdminNavBar from "./AdminNavBar";
import { isAdminAuthenticated } from "../services/adminApi";

/**
 * Layout wrapper for admin pages.
 * Handles authentication check and redirects non-admin users.
 */
export default function AdminLayout() {
  const navigate = useNavigate();

  useEffect(() => {
    // Check admin authentication
    if (!isAdminAuthenticated()) {
      navigate("/admin-login");
      return;
    }
  }, [navigate]);

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "#f1f5f9" }}>
      <AdminNavBar />
      <Box sx={{ pt: 8, px: 3 }}>
        <Outlet />
      </Box>
    </Box>
  );
}
