import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";

/* layouts */
import CandidateLayout from "./layouts/CandidateLayout";
import AdminLayout from "./admin/AdminLayout";

/* auth */
import Login from "./Login";
import Signup from "./Signup";
import AdminLogin from "./admin/AdminLogin";
import AdminSignup from "./admin/AdminSignup";

/* candidate pages */
import Levels from "./pages/Levels";
import Profile from "./pages/Profile";
import Settings from "./pages/Settings";
import Assessment from "./pages/Assessment";
import CertificatePage from "./components/CertificatePage";
import Certificates from "./pages/Certificates";

/* admin pages */
import AdminDashboard from "./admin/AdminDashboard";
import QuestionPool from "./admin/QuestionPool";
import CandidateList from "./admin/CandidateList";
import CandidateHistory from "./admin/CandidateHistory";
import Results from "./admin/Results";
import AdminProfile from "./admin/AdminProfile";
import AdminSettings from "./admin/Settings";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>

        {/* -------- PUBLIC AUTH -------- */}
        <Route path="/" element={<Navigate to="/login" />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />

        <Route path="/admin-login" element={<AdminLogin />} />
        <Route path="/admin-signup" element={<AdminSignup />} />

        {/* -------- CANDIDATE -------- */}
        <Route element={<CandidateLayout />}>
          <Route path="/skills" element={<Navigate to="/levels" replace />} />
          <Route path="/levels" element={<Levels />} />
          <Route path="/assessment" element={<Assessment />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="/certificate" element={<CertificatePage />} />
          <Route path="/certificates" element={<Certificates />} />
        </Route>

        {/* -------- ADMIN -------- */}
        <Route element={<AdminLayout />}>
          <Route path="/admin/dashboard" element={<AdminDashboard />} />
          <Route path="/admin/question-pool" element={<QuestionPool />} />
          <Route path="/admin/candidates" element={<CandidateList />} />
          <Route path="/admin/history/:id" element={<CandidateHistory />} />
          <Route path="/admin/results" element={<Results />} />
          <Route path="/admin/profile" element={<AdminProfile />} />
          <Route path="/admin/settings" element={<AdminSettings />} />
        </Route>

      </Routes>
    </BrowserRouter>
  );
}
